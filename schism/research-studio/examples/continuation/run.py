#!/usr/bin/env python3
"""Compute a moving checkpoint, consume it in a new process and verify fresh continuation."""
import argparse
import json
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from common import ROOT, SCOPE, check_source, child_environment, fresh, now, read_json, sha256, write_json, write_result_manifest

def command(python, name, arguments, log, env, allow_failure=False):
    args=[str(python),"-B",str(ROOT/name),*map(str,arguments)]
    result=subprocess.run(args,cwd=ROOT,env=env,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=90)
    Path(log).write_text(result.stdout+result.stderr,encoding="utf-8",newline="\n")
    if result.returncode and not allow_failure:
        raise RuntimeError(name+" failed; inspect "+Path(log).name)
    return result

def finish(producer, out, python, env):
    producer, out=Path(producer),Path(out)
    command(python,"consume.py",["--bundle",producer,"--output",out/"receiver"],out/"receiver.log",env)
    command(python,"consume.py",["--bundle",producer,"--output",out/"reference","--mode","reference"],out/"reference.log",env)
    command(python,"verify.py",["--producer",producer,"--receiver",out/"receiver","--reference",out/"reference","--report",out/"verification.json"],out/"verification.log",env)
    controls=[]
    for kind, filename in (("state","state.json"),("model","checkpoint.xml")):
        changed=out/("changed-"+kind+"-bundle")
        shutil.copytree(producer,changed)
        if kind=="state":
            doc=read_json(changed/filename)
            doc["values"][1]+=0.02
            doc["qpos"][0]+=0.02
            write_json(changed/filename,doc)
        else:
            tree=ET.parse(changed/filename)
            body=tree.getroot().find("worldbody/body")
            values=[float(v) for v in body.attrib["pos"].split()]
            values[0]+=0.02
            body.set("pos"," ".join(format(v,".17g") for v in values))
            tree.write(changed/filename,encoding="utf-8",xml_declaration=True)
        rejected_out=out/("rejected-"+kind)
        result=command(python,"consume.py",["--bundle",changed,"--output",rejected_out],out/("changed-"+kind+".log"),env,allow_failure=True)
        reason="Artifact identity mismatch: "+filename
        rejected=result.returncode!=0 and reason in result.stderr and not rejected_out.exists()
        controls.append({"case":"changed_"+kind,"rejected":rejected,"exit_code":result.returncode,
                         "reason":reason,"simulation_started":rejected_out.exists(),
                         "original_bundle_sha256":sha256(producer/"bundle.json"),
                         "unchanged_declared_bundle_sha256":sha256(changed/"bundle.json")})
    # A changed recording is rehashed deliberately; numerical shape validation must still reject it.
    malformed=out/"malformed-recording"
    shutil.copytree(out/"receiver",malformed)
    malformed_result=read_json(malformed/"result.json")
    malformed_result["recording"]["balls"][0]["traj"][-1]=malformed_result["recording"]["balls"][0]["traj"][-1][:2]
    malformed_replay=read_json(malformed/"replay.json")
    malformed_replay["balls"][0]["traj"][-1]=malformed_replay["balls"][0]["traj"][-1][:2]
    write_json(malformed/"replay.json",malformed_replay)
    malformed_result["replay_sha256"]=sha256(malformed/"replay.json")
    write_json(malformed/"result.json",malformed_result)
    bad=command(python,"verify.py",["--producer",producer,"--receiver",malformed,"--reference",out/"reference",
                 "--report",out/"malformed-verification.json"],out/"malformed-recording.log",env,allow_failure=True)
    reason="receiver traj must contain exactly three finite coordinates per sample"
    controls.append({"case":"rehashed_malformed_recording","rejected":bad.returncode!=0 and reason in bad.stderr,
                     "exit_code":bad.returncode,"reason":reason,"simulation_started":False,
                     "replay_identity_rebound":True,"changed_result_sha256":sha256(malformed/"result.json")})
    write_json(out/"negative-controls.json",{"schema":"schism.inert-continuation-negative-controls/1",
               "passed":all(c["rejected"] for c in controls),"cases":controls,
               "scope":"Changed carried identities are rejected before dynamics. A malformed sampled vector with a rebound replay digest is rejected by the standard-library verifier. Integrity and numerical shape evidence, not origin authentication."})
    if not all(c["rejected"] for c in controls):
        raise RuntimeError("A changed carried artifact was accepted")
    verification=read_json(out/"verification.json")
    return {"schema":"schism.inert-continuation-run/1","state":"completed","passed":verification["passed"],
            "completed_utc":now(),"source_manifest_sha256":check_source(),"bundle_sha256":sha256(producer/"bundle.json"),
            "producer":"producer/bundle.json","receiver":"receiver/result.json","reference":"reference/result.json",
            "verification":"verification.json","negative_controls":"negative-controls.json",
            "native_artifact":"producer/checkpoint.xml","native_state":"producer/state.json",
            "metrics":verification["metrics"],"scope":SCOPE}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene",type=Path,default=ROOT/"scene.json")
    parser.add_argument("--plan",type=Path,default=ROOT/"experiment.json")
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--deps",type=Path,help="Existing qualified scientific package directory")
    args=parser.parse_args()
    source=check_source()
    out=fresh(args.output)
    env=child_environment(args.deps)
    summary={"schema":"schism.inert-continuation-run/1","state":"started","started_utc":now(),"source_manifest_sha256":source,"scope":SCOPE}
    write_json(out/"run-summary.json",summary)
    try:
        command(sys.executable,"produce.py",["--scene",args.scene.resolve(),"--plan",args.plan.resolve(),"--output",out/"producer"],out/"producer.log",env)
        summary=finish(out/"producer",out,sys.executable,env)
        write_json(out/"run-summary.json",summary)
        write_result_manifest(out)
        print(json.dumps(summary,indent=2),flush=True)
    except Exception as exc:
        summary.update(state="failed",ended_utc=now(),error=type(exc).__name__+": "+str(exc))
        write_json(out/"run-summary.json",summary)
        raise

if __name__ == "__main__":
    main()
