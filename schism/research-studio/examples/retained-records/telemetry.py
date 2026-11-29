"""Modified data-only extract from the operator-authored PX4 hold verifier.

Reads recorded telemetry and recomputes its analytical results. This module has
no sender, socket, simulator, build or flight execution path. It is a rerun of
retained analytical methods, not an independent decoder. Apache-2.0; see NOTICE.md.
"""
import hashlib
import json
import math
import pathlib
import struct
EXTRA = {0: 50, 22: 220, 32: 185}
MAIN_MODE_OFFBOARD = 6
TOLERANCE = 1e-9

def crc16(data):
    """CRC-16/MCRF4XX, one bit at a time."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0x8408 if crc & 1 else crc >> 1
    return crc

def split_frames(data):
    """Every byte must belong to a well-formed MAVLink frame. Returns (msgid, sysid, compid, payload) tuples."""
    out = []
    offset = 0
    while offset < len(data):
        magic = data[offset]
        if magic == 0xFD:
            length = data[offset + 1]
            if data[offset + 2] != 0:
                raise ValueError("signed or unknown frame flags")
            end = offset + 10 + length
            sysid, compid = data[offset + 5], data[offset + 6]
            msgid = int.from_bytes(data[offset + 7:offset + 10], "little")
            payload = data[offset + 10:end]
        elif magic == 0xFE:
            length = data[offset + 1]
            end = offset + 6 + length
            sysid, compid, msgid = data[offset + 3], data[offset + 4], data[offset + 5]
            payload = data[offset + 6:end]
        else:
            raise ValueError("byte %d is not the start of a frame" % offset)
        if end + 2 > len(data):
            raise ValueError("truncated frame")
        if msgid not in EXTRA:
            raise ValueError("unexpected message %d" % msgid)
        expected = int.from_bytes(data[end:end + 2], "little")
        if crc16(data[offset + 1:end] + bytes([EXTRA[msgid]])) != expected:
            raise ValueError("checksum failure at byte %d" % offset)
        out.append((msgid, sysid, compid, payload))
        offset = end + 2
    return out

def pad(payload, size):
    return payload + bytes(max(0, size - len(payload)))

def read_hold(path):
    positions, beats = [], []
    for msgid, sysid, compid, payload in split_frames(pathlib.Path(path).read_bytes()):
        if (sysid, compid) != (1, 1):
            raise ValueError("frame from another sender")
        if msgid == 32:
            t, x, y, z, _vx, _vy, _vz = struct.unpack("<I6f", pad(payload, 28))
            positions.append((t, x, y, z))
        elif msgid == 0:
            custom, _type, _autopilot, base, _status, _version = struct.unpack("<IBBBBB", pad(payload, 9))
            beats.append((bool(base & 128), (custom >> 16) & 0xFF))
        else:
            raise ValueError("unexpected message in hold capture")
    return positions, beats

def hold_numbers(positions, beats):
    if not positions:
        return {"position_messages": 0, "heartbeats": len(beats)}
    _t0, x0, y0, _z0 = positions[0]
    drift = [math.hypot(x - x0, y - y0) for _t, x, y, _z in positions]
    altitude = [-z for _t, _x, _y, z in positions]
    mean = sum(altitude) / len(altitude)
    return {
        "position_messages": len(positions),
        "heartbeats": len(beats),
        "simulator_seconds": (positions[-1][0] - positions[0][0]) / 1000.0,
        "hold_max_drift_m": max(drift),
        "hold_final_drift_m": drift[-1],
        "alt_sd_m": math.sqrt(sum((a - mean) ** 2 for a in altitude) / len(altitude)),
        "armed_throughout": bool(beats) and all(armed for armed, _mode in beats),
        "offboard_throughout": bool(beats) and all(mode == MAIN_MODE_OFFBOARD for _armed, mode in beats),
        "time_monotonic": all(b[0] >= a[0] for a, b in zip(positions, positions[1:])),
    }

def complete(flight, numbers, rules):
    low, high = rules["hold_simulator_seconds"]
    return bool(
        flight.get("armed") and not flight.get("force_arm_used") and flight.get("takeoff_reached")
        and numbers.get("position_messages", 0) >= rules["hold_position_messages_min"]
        and low <= numbers.get("simulator_seconds", -1) <= high
        and numbers.get("armed_throughout") and numbers.get("offboard_throughout") and numbers.get("time_monotonic"))

def median(values):
    ordered = sorted(values)
    n = len(ordered)
    if n == 0:
        return None
    return ordered[n // 2] if n % 2 else (ordered[n // 2 - 1] + ordered[n // 2]) / 2.0

def greater_test(a, b):
    """One-sided Mann-Whitney U for 'a tends to be larger than b', by direct pair counting."""
    n1, n2 = len(a), len(b)
    if n1 < 3 or n2 < 3:
        return None
    u = sum(1.0 if x > y else 0.5 if x == y else 0.0 for x in a for y in b)
    counts = {}
    for value in list(a) + list(b):
        counts[value] = counts.get(value, 0) + 1
    n = n1 + n2
    ties = sum(c ** 3 - c for c in counts.values())
    variance = n1 * n2 / 12.0 * ((n + 1) - ties / (n * (n - 1)))
    if variance <= 0:
        return {"u": u, "z": 0.0, "p_one_sided": 0.5}
    z = (u - n1 * n2 / 2.0) / math.sqrt(variance)
    return {"u": u, "z": z, "p_one_sided": 0.5 * math.erfc(z / math.sqrt(2.0))}

def rank_correlation(x, y):
    def ranks(values):
        order = sorted(range(len(values)), key=lambda i: values[i])
        out = [0.0] * len(values)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
                j += 1
            for k in range(i, j + 1):
                out[order[k]] = (i + j) / 2.0 + 1.0
            i = j + 1
        return out
    if len(x) < 3:
        return None
    rx, ry = ranks(x), ranks(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    spread = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return sum((a - mx) * (b - my) for a, b in zip(rx, ry)) / spread if spread else None

def describe(plan, table):
    """Context for reading the comparison. None of it is a pass mark."""
    older, newer = (r["version"] for r in plan["releases"])
    done = {v: {r["flight"]: r for r in table if r["release"] == v and r["completed"]} for v in (older, newer)}
    shared = sorted(set(done[older]) & set(done[newer]))
    neighbours = {}
    for version in (older, newer):
        numbers = sorted(done[version])
        neighbours[version] = {}
        for metric in ("hold_max_drift_m", "alt_sd_m"):
            values = [done[version][n][metric] for n in numbers]
            neighbours[version][metric] = rank_correlation(values[:-1], values[1:])
    return {
        "same_start_pairs": len(shared),
        "older_drifts_further_in": sum(1 for n in shared if done[older][n]["hold_max_drift_m"] > done[newer][n]["hold_max_drift_m"]),
        "older_wanders_more_in": sum(1 for n in shared if done[older][n]["alt_sd_m"] > done[newer][n]["alt_sd_m"]),
        "neighbour_rank_correlation": neighbours,
        "reading": "Flights of one release at neighbouring start moments resemble each other, so the flights are not "
                   "independent draws and the test's p-values overstate the certainty. The same-start counts do not "
                   "rest on that assumption.",
    }

def close(a, b):
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str) or isinstance(b, str):
        return a == b
    return abs(a - b) <= TOLERANCE * max(1.0, abs(a), abs(b))

def compare(plan, flights_per_release, table):
    """Release summary and the declared comparison, from per-flight rows."""
    accept = plan["acceptance"]
    older, newer = (r["version"] for r in plan["releases"])
    releases = {}
    for version in (older, newer):
        rows = [r for r in table if r["release"] == version]
        done = [r for r in rows if r["completed"]]
        entry = {"planned": flights_per_release, "flown": len(rows), "completed": len(done),
                 "completion_fraction": len(done) / flights_per_release if flights_per_release else 0.0,
                 "landed": sum(1 for r in rows if r.get("landed"))}
        for metric in ("hold_max_drift_m", "hold_final_drift_m", "alt_sd_m"):
            values = [r[metric] for r in done]
            entry[metric] = {"median": median(values), "min": min(values) if values else None,
                             "max": max(values) if values else None}
        releases[version] = entry
    valid = all(releases[v]["completion_fraction"] >= accept["completion_fraction_min"] for v in releases)
    comparison = {"valid": valid, "alpha": accept["alpha"], "older": older, "newer": newer,
                  "as_declared": flights_per_release == plan["flights_per_release"]}
    for name in ("primary", "secondary"):
        metric = accept[name]["metric"]
        a = [r[metric] for r in table if r["release"] == older and r["completed"]]
        b = [r[metric] for r in table if r["release"] == newer and r["completed"]]
        test = greater_test(a, b)
        entry = {"metric": metric, "claim": accept[name]["claim"]}
        if test is None:
            entry.update({"u": None, "z": None, "p_one_sided": None, "supported": False})
        else:
            entry.update(test)
            entry["supported"] = bool(valid and test["p_one_sided"] < accept["alpha"])
        comparison[name] = entry
    return releases, comparison
