#!/usr/bin/env python3
"""Receive-only PX4 startup observation. It contains no MAVLink send path."""
import collections
import hashlib
import json
import os
import pathlib
import signal
import socket
import struct
import subprocess
import sys
import time

PIN = "935addf1d6bec6e955b155494a52e7eb4b750eb3"
WINDOW_SECONDS = 20.0
BIN = pathlib.Path("/opt/px4/build/px4_sitl_default/bin/px4")
STARTUP = pathlib.Path("/opt/px4/build/px4_sitl_default/etc")

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def crc_x25(data):
    value = 0xFFFF
    for byte in data:
        tmp = byte ^ (value & 0xFF)
        tmp ^= (tmp << 4) & 0xFF
        value = ((value >> 8) ^ (tmp << 8) ^ (tmp << 3) ^ (tmp >> 4)) & 0xFFFF
    return value

def frames(packet):
    offset = 0
    while offset < len(packet):
        marker = packet[offset]
        if marker not in (0xFE, 0xFD):
            offset += 1
            continue
        header_len = 6 if marker == 0xFE else 10
        if offset + header_len > len(packet):
            break
        payload_len = packet[offset + 1]
        signed_len = 13 if marker == 0xFD and packet[offset + 2] & 1 else 0
        total = header_len + payload_len + 2 + signed_len
        if offset + total > len(packet):
            break
        frame = packet[offset:offset + total]
        msg_id = frame[5] if marker == 0xFE else int.from_bytes(frame[7:10], "little")
        yield frame, header_len, msg_id
        offset += total

def decode_heartbeat(frame, header_len):
    size = frame[1]
    if size != 9:
        raise ValueError("Heartbeat payload size")
    if frame[0] == 0xFD and frame[2] != 0:
        raise ValueError("Unexpected incompatible flags")
    expected = int.from_bytes(frame[header_len + size:header_len + size + 2], "little")
    if crc_x25(frame[1:header_len + size] + bytes([50])) != expected:
        raise ValueError("Heartbeat checksum")
    custom, vehicle, autopilot, base, status, version = struct.unpack("<IBBBBB", frame[header_len:header_len + size])
    return {
        "system_id": frame[3] if frame[0] == 0xFE else frame[5],
        "component_id": frame[4] if frame[0] == 0xFE else frame[6],
        "custom_mode": custom, "vehicle_type": vehicle, "autopilot": autopilot,
        "base_mode": base, "system_status": status, "mavlink_version": version,
        "armed": bool(base & 128),
    }

def live_process_group(group):
    live = []
    for entry in pathlib.Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            stat = (entry / "stat").read_text()
            fields = stat[stat.rfind(")") + 2:].split()
            if int(fields[2]) == group and fields[0] != "Z":
                live.append(int(entry.name))
        except (OSError, ValueError, IndexError):
            continue
    return live

def main():
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    state = out / "state"
    state.mkdir(exist_ok=False)
    build = json.loads(pathlib.Path("/case-build/build.json").read_text())
    if build["upstream"]["commit"] != PIN or sha(BIN) != build["binary_sha256"]:
        raise RuntimeError("Source or executable identity does not match build receipt")
    (out / "build.json").write_text(json.dumps(build, indent=2, sort_keys=True) + "\n")
    (out / "build.log").write_bytes(pathlib.Path("/case-build/build.log").read_bytes())
    (out / "PX4-LICENSE.txt").write_bytes(pathlib.Path("/opt/px4/LICENSE").read_bytes())
    environment = {
        "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        "LANG": "C.UTF-8", "PX4_SIM_MODEL": "none", "HEADLESS": "1",
    }
    argv = [str(BIN), "-d", "-w", str(state), str(STARTUP)]
    observed = []
    counts = collections.Counter()
    receive_errors = []
    packet_count = 0
    packet_bytes = 0
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 14540))
    sock.settimeout(0.2)
    started = time.monotonic()
    process = None
    forced = False
    exit_code = None
    with (out / "px4.log").open("wb") as log:
        try:
            process = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, env=environment, start_new_session=True)
            while time.monotonic() - started < WINDOW_SECONDS:
                if process.poll() is not None:
                    break
                try:
                    packet, address = sock.recvfrom(65535)
                except socket.timeout:
                    continue
                packet_count += 1
                packet_bytes += len(packet)
                for frame, header_len, msg_id in frames(packet):
                    counts[str(msg_id)] += 1
                    if msg_id == 0:
                        try:
                            heartbeat = decode_heartbeat(frame, header_len)
                            heartbeat["elapsed_ns"] = time.monotonic_ns() - int(started * 1e9)
                            heartbeat["raw_hex"] = frame.hex()
                            observed.append(heartbeat)
                        except ValueError as exc:
                            receive_errors.append(str(exc))
        finally:
            sock.close()
            if process is not None:
                if process.poll() is None:
                    os.killpg(process.pid, signal.SIGTERM)
                try:
                    exit_code = process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    forced = True
                    os.killpg(process.pid, signal.SIGKILL)
                    exit_code = process.wait(timeout=3)
    remaining = live_process_group(process.pid) if process is not None else []
    elapsed = time.monotonic() - started
    (out / "heartbeats.jsonl").write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in observed))
    receipt = {
        "schema": "px4-passive-observation@1",
        "subject": "upstream PX4-Autopilot",
        "claim_scope": "Native source-bound startup and receive-only disarmed identity telemetry",
        "environment": environment, "argv": argv,
        "observation_window_seconds": WINDOW_SECONDS, "elapsed_seconds": elapsed,
        "received_datagrams": packet_count, "received_bytes": packet_bytes,
        "message_counts": dict(sorted(counts.items())), "heartbeat_count": len(observed),
        "receive_errors": receive_errors, "transmitted_frames": 0,
        "socket_binding": "127.0.0.1:14540",
        "observer_sha256": sha(pathlib.Path(__file__)),
        "shutdown": {"signal": "SIGTERM", "forced_kill": forced, "exit_code": exit_code, "live_group_members_after": len(remaining)},
        "health_scope": "Heartbeat system_status and retained startup health warnings only; no flight qualification",
    }
    (out / "observation.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    return 0 if observed and not receive_errors and not forced and not remaining and exit_code == 0 else 2

if __name__ == "__main__":
    raise SystemExit(main())
