#!/usr/bin/env python3
"""Compare saved segmented and uninterrupted native dynamics and analytic contact bounds."""
import argparse
import math
from pathlib import Path
from common import SCOPE, check_source, finite, identity, now, read_bundle, read_json, sha256, support, write_json

def validate_recording(record, scene, plan, expected_frames, start_s, label):
    if not isinstance(record, dict) or type(record.get("frames")) is not int or record["frames"] != expected_frames:
        raise ValueError(label + " sample count differs from the declared grid")
    if not finite(record.get("fps")) or record["fps"] != plan["fps"]:
        raise ValueError(label + " sample rate differs from the declared grid")
    times = record.get("frame_times_s")
    if not isinstance(times, list) or len(times) != expected_frames or not all(finite(t) for t in times):
        raise ValueError(label + " must contain exactly frames finite sample times")
    if any(abs(t-(start_s+i/plan["fps"])) > 1e-10 for i,t in enumerate(times)):
        raise ValueError(label + " sample times differ from the declared grid")
    balls = record.get("balls")
    if not isinstance(balls, list) or len(balls) != len(scene["balls"]):
        raise ValueError(label + " sphere count differs from the declared scene")
    for ball, declared in zip(balls, scene["balls"]):
        if not isinstance(ball, dict) or ball.get("id") != declared["id"] or not finite(ball.get("r")) or ball["r"] != declared["r_m"]:
            raise ValueError(label + " sphere identity or radius differs from the declared scene")
        for field in ("traj", "velocity"):
            samples = ball.get(field)
            if not isinstance(samples, list) or len(samples) != expected_frames:
                raise ValueError(label + " " + field + " must contain exactly frames samples")
            if any(not isinstance(v, list) or len(v) != 3 or not all(finite(x) for x in v) for v in samples):
                raise ValueError(label + " " + field + " must contain exactly three finite coordinates per sample")
    if type(record.get("max_contacts")) is not int or record["max_contacts"] < 0:
        raise ValueError(label + " contact count must be a nonnegative integer")

def validate_state(state, scene, expected_size, expected_shape, label):
    if not isinstance(state, dict) or state.get("schema") != "schism.mujoco-integration-state/1":
        raise ValueError(label + " native state schema is invalid")
    if state.get("engine") != "MuJoCo" or state.get("engine_version") != "4.0.1" or state.get("signature_name") != "mjSTATE_INTEGRATION" or type(state.get("signature")) is not int or state["signature"] != 32767:
        raise ValueError(label + " native state signature differs from the pinned engine")
    if type(state.get("size")) is not int or state["size"] <= 0 or state["size"] != expected_size:
        raise ValueError(label + " native state size differs from the checkpoint")
    if state.get("model_shape") != expected_shape:
        raise ValueError(label + " native model shape differs from the checkpoint")
    shape = state["model_shape"]
    keys = {"nq","nv","na","nu","nbody","ngeom","nmocap","nuserdata","nplugin"}
    if not isinstance(shape, dict) or set(shape) != keys or any(type(v) is not int or v < 0 for v in shape.values()):
        raise ValueError(label + " native model dimensions are invalid")
    if shape["nq"] != 7*len(scene["balls"]) or shape["nv"] != 6*len(scene["balls"]) or shape["nbody"] != len(scene["balls"])+1:
        raise ValueError(label + " native model dimensions disagree with the sphere count")
    for field, count in (("values",expected_size),("qpos",shape["nq"]),("qvel",shape["nv"])):
        values = state.get(field)
        if not isinstance(values,list) or len(values) != count or not all(finite(v) for v in values):
            raise ValueError(label + " " + field + " must contain its exact finite vector")
    if not finite(state.get("time_s")) or state["time_s"] != state["values"][0]:
        raise ValueError(label + " native state time is invalid")


def verify(producer, receiver, reference):
    source = check_source()
    root, bundle, scene, plan = read_bundle(producer)
    produced = read_json(root / "producer-result.json")
    state = read_json(root / "state.json")
    received = read_json(receiver / "result.json")
    direct = read_json(reference / "result.json")
    final = read_json(receiver / "final-state.json")
    direct_final = read_json(reference / "final-state.json")
    # Validate exact shapes and finite values before any zip, max or numerical comparison.
    expected_size, expected_shape = state.get("size"), state.get("model_shape")
    for label, saved in (("checkpoint",state),("producer initial",produced["initial_state"]),
                         ("receiver initial",received["initial_state"]),("reference initial",direct["initial_state"]),
                         ("receiver final",final),("reference final",direct_final)):
        validate_state(saved,scene,expected_size,expected_shape,label)
    producer_frames=int(round(plan["checkpoint_s"]*plan["fps"]))+1
    receiver_frames=int(round((plan["duration_s"]-plan["checkpoint_s"])*plan["fps"]))+1
    reference_frames=int(round(plan["duration_s"]*plan["fps"]))+1
    validate_recording(produced["recording"],scene,plan,producer_frames,0.0,"producer")
    validate_recording(received["recording"],scene,plan,receiver_frames,plan["checkpoint_s"],"receiver")
    validate_recording(direct["recording"],scene,plan,reference_frames,0.0,"reference")
    checks = []
    def check(name, passed, detail=None):
        checks.append({"name":name, "passed":bool(passed), "detail":detail})
    check("source-closure", source == bundle["source_manifest_sha256"] == produced["source_manifest_sha256"] == received["source_manifest_sha256"] == direct["source_manifest_sha256"])
    for label, folder, result in (("receiver", receiver, received), ("reference", reference, direct)):
        check(label + "-completed", result["state"] == "completed" and result["new_simulation"] is True)
        check(label + "-same-bundle", result["bundle_sha256"] == sha256(root / "bundle.json"))
        check(label + "-model-identity", result["input_model_sha256"] == sha256(root / "checkpoint.xml"))
        check(label + "-state-identity", result["input_state_sha256"] == sha256(root / "state.json"))
        check(label + "-final-identity", result["final_state_sha256"] == sha256(folder / "final-state.json"))
        check(label + "-replay-identity", result["replay_sha256"] == sha256(folder / "replay.json"))
        check(label + "-native-keyframe", result["native_keyframe_loaded"] and result["keyframe_matches_state"])
        replay = read_json(folder / "replay.json")
        check(label + "-replay-actual-samples", replay["balls"] == [{k:b[k] for k in ("id","r","traj")} for b in result["recording"]["balls"]])
    check("separate-invocations", len({produced["invocation_id"],received["invocation_id"],direct["invocation_id"]}) == 3)
    check("same-producer", received["producer_invocation_id"] == direct["producer_invocation_id"] == produced["invocation_id"])
    check("consumer-starts-from-complete-native-state", received["mode"] == "continue" and received["initial_state"] == state)
    check("reference-starts-from-initial-state", direct["mode"] == "reference" and direct["initial_state"] == produced["initial_state"])
    check("checkpoint-moving", max(abs(v) for v in state["qvel"]) > 1e-4)
    check("checkpoint-before-first-contact", produced["recording"]["max_contacts"] == 0)
    check("receiver-computes-contact", received["recording"]["max_contacts"] > 0)
    check("reference-computes-contact", direct["recording"]["max_contacts"] > 0)
    checkpoint_frames = int(round(plan["checkpoint_s"] * plan["fps"]))
    rec, ref = received["recording"], direct["recording"]
    expected_ids = [b["id"] for b in scene["balls"]]
    check("retained-sphere-identities", [b["id"] for b in rec["balls"]] == [b["id"] for b in ref["balls"]] == expected_ids)
    check("sample-counts", rec["frames"] == int(round((plan["duration_s"]-plan["checkpoint_s"])*plan["fps"]))+1 and ref["frames"] == int(round(plan["duration_s"]*plan["fps"]))+1)
    check("integration-accounting", produced["integration_steps"] == int(round(plan["checkpoint_s"]/plan["timestep_s"])) and received["integration_steps"] + produced["integration_steps"] == direct["integration_steps"] == int(round(plan["duration_s"]/plan["timestep_s"])))
    time_error = max(abs(a-b) for a,b in zip(rec["frame_times_s"],ref["frame_times_s"][checkpoint_frames:]))
    check("sample-time-continuity", time_error < 1e-10)
    position_error = velocity_error = 0.0
    for a,b in zip(rec["balls"],ref["balls"]):
        for field in ("traj","velocity"):
            if len(a[field]) != rec["frames"] or len(b[field]) != ref["frames"]:
                raise ValueError("Malformed sampled state shape")
            error = max(abs(x-y) for ar,br in zip(a[field],b[field][checkpoint_frames:]) for x,y in zip(ar,br))
            if field == "traj": position_error=max(position_error,error)
            else: velocity_error=max(velocity_error,error)
    if len(final["values"]) != len(direct_final["values"]):
        raise ValueError("Final native state shapes differ")
    state_error = max(abs(a-b) for a,b in zip(final["values"],direct_final["values"]))
    check("continued-positions-match-reference", position_error <= plan["acceptance"]["continuation_position_m"], {"max_error_m":position_error})
    check("continued-velocities-match-reference", velocity_error <= plan["acceptance"]["continuation_state_abs"], {"max_error_m_s":velocity_error})
    check("complete-native-state-matches-reference", state_error <= plan["acceptance"]["continuation_state_abs"], {"max_absolute_error":state_error})
    rest_error = max(abs(ball["traj"][-1][2] - support(scene,declared) - declared["r_m"]) for ball,declared in zip(rec["balls"],scene["balls"]))
    speed = max(math.sqrt(sum(v*v for v in b["velocity"][-1])) for b in rec["balls"])
    tail = int(round(plan["rest_window_s"]*plan["fps"]))+1
    rest_motion = max(math.dist(pos,b["traj"][-1]) for b in rec["balls"] for pos in b["traj"][-tail:])
    check("analytic-support-height", rest_error <= plan["acceptance"]["rest_height_m"], {"max_error_m":rest_error})
    check("settled-speed", speed <= plan["acceptance"]["settled_speed_m_s"], {"max_speed_m_s":speed})
    check("settled-window", rest_motion <= plan["acceptance"]["rest_window_m"], {"max_motion_m":rest_motion})
    predicted_error = max(abs(b["traj"][-1][2] - (d["start_m"][2]-.5*9.81*plan["checkpoint_s"]**2)) for b,d in zip(produced["recording"]["balls"],scene["balls"]))
    check("checkpoint-free-fall", predicted_error <= 9.81*plan["checkpoint_s"]*plan["timestep_s"]+1e-9, {"max_error_m":predicted_error})
    metrics = [
        {"label":"Spheres","value":len(scene["balls"]),"unit":"objects","scope":"One authored configuration."},
        {"label":"Producer steps","value":produced["integration_steps"],"unit":"steps","scope":"Fresh dynamics before transfer."},
        {"label":"Receiver steps","value":received["integration_steps"],"unit":"steps","scope":"Fresh dynamics from the carried moving state, through contact."},
        {"label":"Uninterrupted reference steps","value":direct["integration_steps"],"unit":"steps","scope":"Separate direct numerical reference, not another input configuration."},
        {"label":"Maximum continuation position difference","value":position_error,"unit":"m","scope":"Receiver samples against the corresponding uninterrupted reference samples."},
        {"label":"Maximum full native state difference","value":state_error,"unit":"absolute","scope":"Complete final mjSTATE_INTEGRATION vectors; components retain their native units."},
        {"label":"Maximum support-height error","value":rest_error,"unit":"m","scope":"Analytic flat support plus sphere radius."}]
    return {"schema":"schism.inert-continuation-verification/1","passed":all(x["passed"] for x in checks),
            "verified_utc":now(),"source_manifest_sha256":source,"bundle_sha256":sha256(root/"bundle.json"),
            "producer_result":identity(root/"producer-result.json"),"receiver_result":identity(receiver/"result.json"),
            "reference_result":identity(reference/"result.json"),"checks":checks,"metrics":metrics,"scope":SCOPE,
            "method":"Standard-library verification of saved states, trajectories, carried identity and analytic flat-support expectations. Dynamics were computed by separate producer, receiver and reference processes."}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--producer",type=Path,required=True)
    parser.add_argument("--receiver",type=Path,required=True)
    parser.add_argument("--reference",type=Path,required=True)
    parser.add_argument("--report",type=Path,required=True)
    args=parser.parse_args()
    if args.report.exists():
        raise ValueError("Preserve existing report; choose a new path")
    result=verify(args.producer.resolve(),args.receiver.resolve(),args.reference.resolve())
    write_json(args.report,result)
    print(__import__("json").dumps({"passed":result["passed"],"checks":len(result["checks"]),"failed":[c["name"] for c in result["checks"] if not c["passed"]]}),flush=True)
    raise SystemExit(0 if result["passed"] else 1)

if __name__ == "__main__":
    main()
