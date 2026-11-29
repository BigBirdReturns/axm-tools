#!/usr/bin/env python3
"""Consume a native moving checkpoint, or compute its uninterrupted numerical reference."""
import argparse
import math
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from common import SCOPE, advance, check_source, finite, fresh, model_shape, native_state, now, read_bundle, read_json, runtime, sha256, validate_inputs, write_json

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True, help="Producer directory containing bundle.json")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=("continue", "reference"), default="continue")
    args = parser.parse_args()
    source_digest = check_source()
    root, bundle, scene, plan = read_bundle(args.bundle)
    if bundle["source_manifest_sha256"] != source_digest:
        raise ValueError("The receiver source differs from the producer's declared source")
    state = read_json(root / "state.json")
    if state.get("schema") != "schism.mujoco-integration-state/1" or not isinstance(state.get("values"), list) or not all(finite(v) for v in state["values"]):
        raise ValueError("Malformed native state")
    xml = ET.parse(root / "checkpoint.xml").getroot()
    if xml.tag != "mujoco" or any(n.tag not in {"mujoco","compiler","option","worldbody","geom","body","joint","keyframe","key"} or "file" in n.attrib for n in xml.iter()):
        raise ValueError("The bounded handoff accepts only the self-contained inert model")
    out = fresh(args.output)
    result = {"schema": "schism.inert-continuation-consumer/1", "state": "started", "mode": args.mode,
              "started_utc": now(), "invocation_id": uuid.uuid4().hex,
              "producer_invocation_id": bundle["producer_invocation_id"],
              "bundle_sha256": sha256(root / "bundle.json"), "source_manifest_sha256": source_digest,
              "input_model_sha256": sha256(root / "checkpoint.xml"), "input_state_sha256": sha256(root / "state.json"),
              "scope": SCOPE}
    write_json(out / "attempt.json", result)
    try:
        np, mujoco, env = runtime()
        if bundle["engine_version"] != env["mujoco"] or state["engine_version"] != env["mujoco"]:
            raise ValueError("Native checkpoint requires its recorded engine version")
        model = mujoco.MjModel.from_xml_path(str(root / "checkpoint.xml"))
        signature = int(mujoco.mjtState.mjSTATE_INTEGRATION)
        if state["signature_name"] != "mjSTATE_INTEGRATION" or state["signature"] != signature or state["size"] != mujoco.mj_stateSize(model, signature) or len(state["values"]) != state["size"] or state["model_shape"] != model_shape(model):
            raise ValueError("State signature or native model shape mismatch")
        data = mujoco.MjData(model)
        key = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_KEY, "handoff")
        if key < 0:
            raise ValueError("Native handoff keyframe missing")
        mujoco.mj_resetDataKeyframe(model, data, key)
        keyframe_matches = data.time == state["time_s"] and data.qpos.tolist() == state["qpos"] and data.qvel.tolist() == state["qvel"]
        if not keyframe_matches:
            raise ValueError("Native keyframe and complete integration state disagree")
        total, checkpoint, every = validate_inputs(scene, plan)
        if args.mode == "continue":
            mujoco.mj_setState(model, data, np.asarray(state["values"], dtype=np.float64), signature)
            steps = total - checkpoint
        else:
            mujoco.mj_resetData(model, data)
            steps = total
        initial = native_state(np, mujoco, model, data)
        if args.mode == "continue" and initial != state:
            raise ValueError("Native restoration changed the declared integration state")
        recording = advance(np, mujoco, model, data, scene, steps, every)
        recording["fps"] = plan["fps"]
        final = native_state(np, mujoco, model, data)
        write_json(out / "final-state.json", final)
        replay = {"schema": "schism.inert-continuation-replay/1", "units": scene["units"],
                  "frames": recording["frames"], "fps": recording["fps"],
                  "frame_times_s": recording["frame_times_s"],
                  "balls": [{k: b[k] for k in ("id","r","traj")} for b in recording["balls"]],
                  "scene": {"floor_z_m": scene["floor_z_m"], "platforms": scene["platforms"], "units": "m"},
                  "scope": "Fresh dynamics after the carried checkpoint." if args.mode == "continue" else "Fresh uninterrupted numerical reference."}
        write_json(out / "replay.json", replay)
        result.update(state="completed", ended_utc=now(), runtime=env, new_simulation=True, integration_steps=steps,
                      native_keyframe_loaded=True, keyframe_matches_state=True, initial_state=initial,
                      recording=recording, final_state_sha256=sha256(out / "final-state.json"),
                      replay_sha256=sha256(out / "replay.json"), unique_configurations=1)
        write_json(out / "result.json", result)
        write_json(out / "attempt.json", result)
        if check_source() != source_digest:
            raise ValueError("Source changed during consumption")
        print(__import__("json").dumps({"state":"completed", "mode":args.mode, "integration_steps":steps,
              "start_s":initial["time_s"], "end_s":final["time_s"], "max_contacts":recording["max_contacts"]}), flush=True)
    except Exception as exc:
        result.update(state="failed", ended_utc=now(), error=type(exc).__name__ + ": " + str(exc))
        write_json(out / "attempt.json", result)
        raise

if __name__ == "__main__":
    main()
