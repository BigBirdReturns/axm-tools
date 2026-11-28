#!/usr/bin/env python3
"""Record upstream source and native build identity; no PX4 execution."""
import hashlib
import json
import pathlib
import subprocess
import sys

PIN = "935addf1d6bec6e955b155494a52e7eb4b750eb3"
REPO = "https://github.com/PX4/PX4-Autopilot.git"
BASE = "ubuntu:24.04@sha256:9a04f13b3f80ef056361e30868593b1cfd2279fe19e4081cb93a90bf56819d6a"

def command(argv):
    return subprocess.check_output(argv, text=True).strip()

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def snapshot(src):
    def git(*args):
        return command(["git", "-C", str(src), *args])
    submodules = git("submodule", "status", "--recursive").splitlines()
    if any(line[0] in "-+U" for line in submodules if line):
        raise RuntimeError("Uninitialized or mismatched submodule")
    status = git("status", "--porcelain", "--untracked-files=normal")
    if status:
        raise RuntimeError("Upstream source has changes: " + status)
    if git("rev-parse", "HEAD") != PIN or git("remote", "get-url", "origin") != REPO:
        raise RuntimeError("Upstream source identity mismatch")
    return {
        "repository": REPO, "commit": PIN, "tree": git("rev-parse", "HEAD^{tree}"),
        "git_status": status,
        "submodules": [{"commit": line.strip().split()[0], "path": line.strip().split()[1]} for line in submodules if line],
        "license_sha256": digest(src / "LICENSE"),
        "startup_sources": {p: digest(src / p) for p in [
            "ROMFS/px4fmu_common/init.d-posix/rcS",
            "ROMFS/px4fmu_common/init.d-posix/px4-rc.simulator",
            "ROMFS/px4fmu_common/init.d-posix/px4-rc.sihsim",
            "ROMFS/px4fmu_common/init.d-posix/px4-rc.mavlink",
            "platforms/posix/src/px4/common/main.cpp",
        ]},
    }

def main():
    phase, source, dest = sys.argv[1:]
    src = pathlib.Path(source)
    output = pathlib.Path(dest)
    source_now = snapshot(src)
    if phase == "before":
        result = source_now
    elif phase == "after":
        before = json.loads((output.parent / "source-before.json").read_text())
        if source_now != before:
            raise RuntimeError("Source changed during build")
        binary = src / "build/px4_sitl_default/bin/px4"
        if not binary.is_file():
            raise RuntimeError("PX4 binary is missing")
        result = {
            "schema": "px4-passive-build@1",
            "upstream": source_now,
            "base_image": BASE,
            "platform": "linux/amd64",
            "build_command": "make -j8 px4_sitl_default PYTHON_EXECUTABLE=/usr/bin/python3",
            "binary_sha256": digest(binary),
            "binary_bytes": binary.stat().st_size,
            "build_log_sha256": digest(output.parent / "build.log"),
            "build_recorder_sha256": digest(pathlib.Path(__file__)),
            "git_version_header": (src / "build/px4_sitl_default/src/lib/version/build_git_version.h").read_text(),
            "toolchain": {name: command(args) for name, args in {
                "gcc": ["gcc", "--version"], "cmake": ["cmake", "--version"],
                "python": ["python3", "--version"], "ninja": ["ninja", "--version"],
            }.items()},
            "debian_packages": command(["dpkg-query", "-W", "-f", "${Package}=${Version}\\n"]).splitlines(),
            "python_packages": command(["python3", "-m", "pip", "freeze"]).splitlines(),
        }
    else:
        raise ValueError("phase must be before or after")
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")

if __name__ == "__main__":
    main()
