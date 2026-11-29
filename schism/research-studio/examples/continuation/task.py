#!/usr/bin/env python3
"""Two explicit SCHISM invocations: produce a moving checkpoint, then consume it."""
import json
import os
from pathlib import Path
from common import ROOT, SCOPE, check_source, check_result_manifest, child_environment, now, read_bundle, read_json, sha256, write_json, write_result_manifest
from run import command, finish

def save(path, value):
    temporary=path.with_suffix(".pending")
    write_json(temporary,value)
    os.replace(temporary,path)

def main():
    source=check_source()
    data=Path(os.environ["SCHISM_DATA"]).resolve()
    data.mkdir(parents=True,exist_ok=True)
    state_path=data/"lifecycle.json"
    state=read_json(state_path) if state_path.exists() else None
    if state:
        if state.get("schema")!="schism.inert-continuation-lifecycle/1" or state.get("source_manifest_sha256")!=source:
            raise ValueError("Lifecycle or source identity mismatch")
        if state["state"]=="completed":
            check_result_manifest(data,state["result_manifest_sha256"])
            read_bundle(data/"producer")
            if sha256(data/"run-summary.json")!=state["run_summary_sha256"]:
                raise ValueError("Completed result identity changed")
            print(json.dumps({"state":"completed","terminal":True,"new_simulation":False,
                              "message":"The carried case is complete; this invocation leaves its result unchanged.",
                              "run_summary_sha256":state["run_summary_sha256"]}),flush=True)
            return 0
        if state["state"]!="checkpoint_ready":
            raise ValueError("Prior invocation is incomplete or failed; preserve its files and inspect lifecycle.json")
    physics_python=os.environ.get("WORLD_PHYSICS_PYTHON")
    if not physics_python:
        raise ValueError("Configure WORLD_PHYSICS_PYTHON to a qualified interpreter with the pinned scientific runtime")
    env=child_environment(os.environ.get("WORLD_PHYSICS_DEPS") or None)
    if state is None:
        if any((data/name).exists() for name in ("producer","receiver","reference","run-summary.json")):
            raise ValueError("Existing dynamics outputs lack a lifecycle; preserve them and use fresh application data")
        state={"schema":"schism.inert-continuation-lifecycle/1","state":"producing","started_utc":now(),
               "source_manifest_sha256":source,"scope":SCOPE}
        save(state_path,state)
        try:
            scene=Path(os.environ.get("CONTINUATION_SCENE") or ROOT/"scene.json").resolve()
            plan=Path(os.environ.get("CONTINUATION_PLAN") or ROOT/"experiment.json").resolve()
            command(physics_python,"produce.py",["--scene",scene,"--plan",plan,"--output",data/"producer"],data/"producer.log",env)
            state.update(state="checkpoint_ready",checkpoint_ready_utc=now(),bundle_sha256=sha256(data/"producer/bundle.json"),
                         next_action="Stop and transfer application data, then explicitly invoke the task to compute continuation.")
            save(state_path,state)
            print(json.dumps(state,indent=2),flush=True)
            return 0
        except Exception as exc:
            state.update(state="failed_production",error=type(exc).__name__+": "+str(exc),ended_utc=now())
            save(state_path,state)
            raise
    if sha256(data/"producer/bundle.json")!=state["bundle_sha256"]:
        raise ValueError("Carried bundle identity changed")
    read_bundle(data/"producer")
    state.update(state="consuming",receiver_started_utc=now())
    save(state_path,state)
    try:
        summary=finish(data/"producer",data,physics_python,env)
        write_json(data/"run-summary.json",summary)
        result_manifest_sha256=write_result_manifest(data)
        state.update(state="completed",completed_utc=now(),run_summary_sha256=sha256(data/"run-summary.json"),
                     result_manifest_sha256=result_manifest_sha256,
                     next_action=None,passed=summary["passed"])
        save(state_path,state)
        print(json.dumps(state,indent=2),flush=True)
        return 0
    except Exception as exc:
        state.update(state="failed_consumption",error=type(exc).__name__+": "+str(exc),ended_utc=now())
        save(state_path,state)
        raise

if __name__=="__main__":
    raise SystemExit(main())
