#!/usr/bin/env python3
"""Shared data and native MuJoCo plumbing for an explicit inert-sphere continuation."""
from __future__ import annotations
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import platform
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
ENGINE_SHA256 = "3116bd212ea0468842b315c82ec22439c79b4d784e4fd1cc44c86740196ecde7"
PINS = {"numpy": "2.3.5", "scipy": "1.18.1", "mujoco-core": "4.0.1"}
BUNDLE_FILES = {"scene.json", "experiment.json", "initial-model.xml", "checkpoint.xml", "state.json", "producer-result.json"}
SCOPE = "New CPU dynamics of authored inert spheres and static supports; one configuration and one carried simulation state. Numerical continuation, without physical-material calibration."

def read_json(path):
    def invalid(value):
        raise ValueError("Nonfinite JSON value: " + value)
    return json.loads(Path(path).read_text(encoding="utf-8"), parse_constant=invalid)

def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8", newline="\n")

def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def identity(path):
    p = Path(path)
    return {"sha256": sha256(p), "bytes": p.stat().st_size}

def fresh(path):
    p = Path(path).resolve()
    p.mkdir(parents=True, exist_ok=False)
    return p

def now():
    return datetime.now(timezone.utc).isoformat()

def check_source():
    doc = read_json(ROOT / "SOURCE-MANIFEST.json")
    if doc.get("schema") != "schism.inert-continuation-source/1":
        raise ValueError("Unsupported source manifest")
    expected = set(source_files())
    rows = doc["files"]
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("Malformed source closure")
    pins = {row["path"]: {"sha256": row["sha256"], "bytes": row["bytes"]} for row in rows}
    if len(rows) != len(pins) or set(pins) != expected:
        raise ValueError("Incomplete source closure")
    for name in sorted(expected):
        if identity(ROOT / name) != pins[name]:
            raise ValueError("Source identity mismatch: " + name)
    if sha256(ROOT / "engine/physics_v33.py") != ENGINE_SHA256:
        raise ValueError("Unchanged model-builder identity mismatch")
    return sha256(ROOT / "SOURCE-MANIFEST.json")

def source_files():
    return ("README.md", "LICENSE", "NOTICE.md", "requirements.txt", "scene.json", "experiment.json",
            "lineage.json", "engine/physics_v33.py", "common.py", "manifest.py", "produce.py",
            "consume.py", "verify.py", "run.py", "task.py", "schism.json")

def runtime():
    if sys.version_info < (3, 12):
        raise ValueError("Python 3.12 or newer is required by the pinned scientific runtime")
    versions = {name: importlib.metadata.version(name) for name in PINS}
    if versions != PINS:
        raise ValueError("Scientific runtime differs from requirements.txt: " + repr(versions))
    import numpy as np
    import mujoco
    return np, mujoco, {"python": platform.python_version(), "system": platform.system(),
                        "machine": platform.machine(), "packages": versions, "mujoco": mujoco.__version__,
                        "renderer": "none", "gpu_used": False}

def finite(value):
    return type(value) in (int, float) and math.isfinite(value)

def triple(value):
    return isinstance(value, list) and len(value) == 3 and all(finite(x) for x in value)

def exact_steps(duration, dt, label):
    n = int(round(duration / dt))
    if n < 1 or abs(n * dt - duration) > 1e-10:
        raise ValueError(label + " must lie on the integration grid")
    return n

def support(scene, ball):
    x, y, _ = ball["start_m"]
    r = ball["r_m"]
    height = scene["floor_z_m"]
    for box in scene["platforms"]:
        lo, hi = box["min_m"], box["max_m"]
        intersects = x + r > lo[0] and x - r < hi[0] and y + r > lo[1] and y - r < hi[1]
        covers = lo[0] + r <= x <= hi[0] - r and lo[1] + r <= y <= hi[1] - r
        if intersects and not covers:
            raise ValueError("The supported flat-contact case requires a complete footprint: " + ball["id"])
        if covers:
            height = max(height, hi[2])
    return height

def validate_inputs(scene, plan):
    if scene.get("schema") != "schism.inert-continuation-scene/1" or plan.get("schema") != "schism.inert-continuation-plan/1":
        raise ValueError("Unsupported input schema")
    if scene.get("units") != {"position": "m", "time": "s", "mass": "kg"}:
        raise ValueError("Inputs must explicitly use metres, seconds and kilograms")
    if not finite(scene.get("floor_z_m")):
        raise ValueError("Finite floor height required")
    balls, boxes = scene.get("balls"), scene.get("platforms")
    if not isinstance(balls, list) or not 1 <= len(balls) <= 64 or not isinstance(boxes, list) or len(boxes) > 32:
        raise ValueError("The bounded case accepts 1-64 spheres and 0-32 supports")
    ids = []
    for box in boxes:
        if not triple(box.get("min_m")) or not triple(box.get("max_m")) or not all(a < b for a,b in zip(box["min_m"],box["max_m"])):
            raise ValueError("Supports need finite increasing three-dimensional bounds")
    for ball in balls:
        if not isinstance(ball.get("id"), str) or not ball["id"] or not triple(ball.get("start_m")) or not finite(ball.get("r_m")) or ball["r_m"] <= 0:
            raise ValueError("Each sphere needs an ID, finite position and positive radius")
        ids.append(ball["id"])
    if len(set(ids)) != len(ids):
        raise ValueError("Sphere IDs must be unique")
    for key in ("timestep_s", "checkpoint_s", "duration_s", "fps", "gravity_m_s2", "rest_window_s"):
        if not finite(plan.get(key)) or plan[key] <= 0:
            raise ValueError("Positive finite plan value required: " + key)
    if plan["gravity_m_s2"] != 9.81:
        raise ValueError("The unchanged owner builder uses gravity 9.81 m/s^2")
    dt, checkpoint, duration, fps = (plan[k] for k in ("timestep_s", "checkpoint_s", "duration_s", "fps"))
    if not 0 < checkpoint < duration <= 10 or not 0 < plan["rest_window_s"] < duration - checkpoint or dt < 0.0001 or dt > 0.01 or fps > 500:
        raise ValueError("Plan exceeds the bounded continuation duration or sampling domain")
    n = exact_steps(duration, dt, "Duration")
    k = exact_steps(checkpoint, dt, "Checkpoint")
    sample = exact_steps(1 / fps, dt, "Sample interval")
    if n > 100000 or n % sample or k % sample:
        raise ValueError("Duration and checkpoint must also lie on the sample grid")
    if abs(plan["rest_window_s"] * fps - round(plan["rest_window_s"] * fps)) > 1e-10:
        raise ValueError("Rest window must lie on the sample grid")
    for ball in balls:
        predicted = ball["start_m"][2] - 0.5 * 9.81 * checkpoint**2
        if predicted - ball["r_m"] <= support(scene, ball) + 9.81 * checkpoint * dt:
            raise ValueError("Checkpoint must precede every sphere's first contact")
    for key in ("continuation_state_abs", "continuation_position_m", "rest_height_m", "settled_speed_m_s", "rest_window_m"):
        if not finite(plan["acceptance"].get(key)) or plan["acceptance"][key] <= 0:
            raise ValueError("Positive finite acceptance tolerance required: " + key)
    return n, k, sample

def model_shape(model):
    return {name: int(getattr(model, name)) for name in ("nq", "nv", "na", "nu", "nbody", "ngeom", "nmocap", "nuserdata", "nplugin")}

def native_state(np, mujoco, model, data):
    signature = int(mujoco.mjtState.mjSTATE_INTEGRATION)
    vector = np.empty(mujoco.mj_stateSize(model, signature), dtype=np.float64)
    mujoco.mj_getState(model, data, vector, signature)
    return {"schema": "schism.mujoco-integration-state/1", "engine": "MuJoCo", "engine_version": mujoco.__version__,
            "signature_name": "mjSTATE_INTEGRATION", "signature": signature, "size": len(vector),
            "model_shape": model_shape(model), "values": vector.tolist(),
            "time_s": float(data.time), "qpos": data.qpos.tolist(), "qvel": data.qvel.tolist()}

def advance(np, mujoco, model, data, scene, steps, every):
    times, positions, velocities = [], [], []
    def capture():
        times.append(float(data.time))
        positions.append(data.qpos.reshape(-1, 7)[:, :3].copy().tolist())
        velocities.append(data.qvel.reshape(-1, 6)[:, :3].copy().tolist())
    capture()
    maximum_contacts = 0
    for step in range(1, steps + 1):
        mujoco.mj_step(model, data)
        maximum_contacts = max(maximum_contacts, int(data.ncon))
        if step % every == 0:
            capture()
    return {"frames": len(times), "fps": None, "frame_times_s": times,
            "balls": [{"id": ball["id"], "r": ball["r_m"],
                       "traj": [row[index] for row in positions],
                       "velocity": [row[index] for row in velocities]} for index, ball in enumerate(scene["balls"])],
            "max_contacts": maximum_contacts}

def read_bundle(path):
    root = Path(path).resolve()
    bundle = read_json(root / "bundle.json")
    if bundle.get("schema") != "schism.inert-continuation-bundle/1" or set(bundle.get("files", {})) != BUNDLE_FILES:
        raise ValueError("Unsupported or incomplete handoff bundle")
    for name in sorted(BUNDLE_FILES):
        p = (root / name).resolve(strict=True)
        if p.parent != root or identity(p) != bundle["files"][name]:
            raise ValueError("Artifact identity mismatch: " + name)
    scene, plan = read_json(root / "scene.json"), read_json(root / "experiment.json")
    validate_inputs(scene, plan)
    return root, bundle, scene, plan

def child_environment(deps=None):
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        env[name] = "1"
    if deps:
        env["PYTHONPATH"] = str(Path(deps).resolve()) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    return env

def write_result_manifest(root):
    root = Path(root).resolve()
    ignored = {"lifecycle.json", "lifecycle.pending", "RESULT-MANIFEST.json"}
    files = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.relative_to(root).as_posix() not in ignored:
            resolved = path.resolve(strict=True)
            if not resolved.is_relative_to(root):
                raise ValueError("Result artifact escapes application data")
            files.append({"path": path.relative_to(root).as_posix(), **identity(path)})
    document = {"schema":"schism.inert-continuation-results/1","source_manifest_sha256":check_source(),
                "files":files,"scope":"Exact retained result files at completion. Lifecycle bookkeeping is separate."}
    write_json(root/"RESULT-MANIFEST.json",document)
    return sha256(root/"RESULT-MANIFEST.json")

def check_result_manifest(root, expected_sha256):
    root = Path(root).resolve()
    if sha256(root/"RESULT-MANIFEST.json") != expected_sha256:
        raise ValueError("Completed result manifest identity changed")
    document = read_json(root/"RESULT-MANIFEST.json")
    if document.get("schema") != "schism.inert-continuation-results/1" or document.get("source_manifest_sha256") != check_source():
        raise ValueError("Completed result manifest source mismatch")
    rows = document.get("files")
    if not isinstance(rows,list) or not rows or len({row["path"] for row in rows}) != len(rows):
        raise ValueError("Completed result manifest is incomplete")
    required = {"run-summary.json","verification.json","negative-controls.json","producer/bundle.json",
                "receiver/result.json","receiver/replay.json","receiver/final-state.json",
                "reference/result.json","reference/replay.json","reference/final-state.json"}
    if not required.issubset({row["path"] for row in rows}):
        raise ValueError("Completed result manifest lacks required outputs")
    for row in rows:
        path = root/row["path"]
        resolved = path.resolve(strict=True)
        if not resolved.is_relative_to(root) or identity(path) != {"sha256":row["sha256"],"bytes":row["bytes"]}:
            raise ValueError("Completed artifact identity mismatch: "+row["path"])
    return document
