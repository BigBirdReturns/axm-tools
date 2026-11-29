#!/usr/bin/env python3
"""Run an authored inert scene to a moving checkpoint and export a portable native handoff."""
import argparse
import sys
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from common import ROOT, BUNDLE_FILES, ENGINE_SHA256, SCOPE, advance, check_source, fresh, identity, native_state, now, read_json, runtime, sha256, validate_inputs, write_json

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=Path, default=ROOT / "scene.json")
    parser.add_argument("--plan", type=Path, default=ROOT / "experiment.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source_digest = check_source()
    scene, plan = read_json(args.scene), read_json(args.plan)
    total, checkpoint, every = validate_inputs(scene, plan)
    out = fresh(args.output)
    attempt = {"schema": "schism.inert-continuation-producer/1", "state": "started", "started_utc": now(),
               "invocation_id": uuid.uuid4().hex, "source_manifest_sha256": source_digest, "scope": SCOPE}
    write_json(out / "attempt.json", attempt)
    try:
        np, mujoco, env = runtime()
        (out / "scene.json").write_bytes(args.scene.read_bytes())
        (out / "experiment.json").write_bytes(args.plan.read_bytes())
        sys.path.insert(0, str(ROOT / "engine"))
        import physics_v33 as physics
        world = physics.plane_xml(scene["floor_z_m"]) + "".join(physics.box_xml(b["min_m"], b["max_m"]) for b in scene["platforms"])
        physics._W["inert-continuation"] = (world, "", None)
        model = physics.build_model("inert-continuation", [b["start_m"] for b in scene["balls"]],
                                    [b["r_m"] for b in scene["balls"]], plan["timestep_s"])
        # Both later processes consume these exact exported model parameters.
        mujoco.mj_saveLastXML(str(out / "initial-model.xml"), model)
        model = mujoco.MjModel.from_xml_path(str(out / "initial-model.xml"))
        data = mujoco.MjData(model)
        initial = native_state(np, mujoco, model, data)
        record = advance(np, mujoco, model, data, scene, checkpoint, every)
        record["fps"] = plan["fps"]
        state = native_state(np, mujoco, model, data)
        if record["max_contacts"] or max(abs(v) for v in state["qvel"]) <= 1e-4:
            raise ValueError("The declared handoff must carry moving spheres before their first contact")
        write_json(out / "state.json", state)
        tree = ET.parse(out / "initial-model.xml")
        keys = ET.SubElement(tree.getroot(), "keyframe")
        ET.SubElement(keys, "key", {"name": "handoff", "time": format(state["time_s"], ".17g"),
                                   "qpos": " ".join(format(v, ".17g") for v in state["qpos"]),
                                   "qvel": " ".join(format(v, ".17g") for v in state["qvel"])})
        ET.indent(tree, space="  ")
        tree.write(out / "checkpoint.xml", encoding="utf-8", xml_declaration=True)
        attempt.update(state="checkpoint_produced", ended_utc=now(), runtime=env, new_simulation=True,
                       integration_steps=checkpoint, remaining_steps=total-checkpoint,
                       unique_configurations=1, spheres=len(scene["balls"]), initial_state=initial,
                       checkpoint_state_sha256=sha256(out / "state.json"),
                       checkpoint_model_sha256=sha256(out / "checkpoint.xml"),
                       input_identities={n: identity(out / n) for n in ("scene.json", "experiment.json")},
                       builder_sha256=ENGINE_SHA256, recording=record,
                       handoff="checkpoint.xml carries a named physical keyframe; state.json carries the complete native mjSTATE_INTEGRATION vector.")
        write_json(out / "producer-result.json", attempt)
        bundle = {"schema": "schism.inert-continuation-bundle/1", "producer_invocation_id": attempt["invocation_id"],
                  "source_manifest_sha256": source_digest, "engine_version": env["mujoco"],
                  "files": {name: identity(out / name) for name in sorted(BUNDLE_FILES)}, "scope": SCOPE}
        write_json(out / "bundle.json", bundle)
        attempt["bundle_sha256"] = sha256(out / "bundle.json")
        write_json(out / "attempt.json", attempt)
        if check_source() != source_digest:
            raise ValueError("Source changed during production")
        print(__import__("json").dumps({"state": attempt["state"], "bundle": str(out / "bundle.json"),
              "checkpoint_s": state["time_s"], "integration_steps": checkpoint, "moving": True, "contacts_before_checkpoint": record["max_contacts"]}), flush=True)
    except Exception as exc:
        attempt.update(state="failed", ended_utc=now(), error=type(exc).__name__ + ": " + str(exc))
        write_json(out / "attempt.json", attempt)
        raise

if __name__ == "__main__":
    main()
