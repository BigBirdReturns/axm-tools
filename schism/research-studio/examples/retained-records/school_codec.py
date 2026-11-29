"""Modified read-only extract from AXM Embodied (Apache-2.0).

This public module retains recorded-transition verification and scenario-record
codecs. Controller execution, simulation runners, network adapters and candidate
training/evaluation paths are excluded. This is a separately identified public
implementation, not the original native module bytes. See SOURCE-PROVENANCE.json.
"""
from __future__ import annotations
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Mapping, Optional
PROTOCOL = 'axm-danger-room/1'
RUN_SCHEMA = 'danger-room-run@1'
ZERO_HASH = '0000000000000000000000000000000000000000000000000000000000000000'

def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def _q(value: float) -> float:
    return round(float(value), 9)

@dataclass(frozen=True)
class AgentState:
    agent_id: str
    x: float
    y: float
    goal_x: float
    goal_y: float
    vx: float = 0.0
    vy: float = 0.0

    def public(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "x": _q(self.x),
            "y": _q(self.y),
            "vx": _q(self.vx),
            "vy": _q(self.vy),
        }

    def goal(self) -> Dict[str, float]:
        return {"x": _q(self.goal_x), "y": _q(self.goal_y)}

@dataclass(frozen=True)
class Fault:
    kind: str
    start_tick: int
    end_tick: int
    agents: tuple[str, ...] = ()
    groups: tuple[tuple[str, ...], ...] = ()

    def active(self, tick: int) -> bool:
        return self.start_tick <= tick < self.end_tick
    def as_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            "kind": self.kind,
            "start_tick": self.start_tick,
            "end_tick": self.end_tick,
        }
        if self.agents:
            out["agents"] = list(self.agents)
        if self.groups:
            out["groups"] = [list(group) for group in self.groups]
        return out

def _state_map(states: Mapping[str, AgentState]) -> Dict[str, Dict[str, Any]]:
    return {agent_id: states[agent_id].public() for agent_id in sorted(states)}

def _apply_actions(
    states: Mapping[str, AgentState],
    actions: Mapping[str, Mapping[str, Any]],
    *,
    dt_s: float,
    world_size: float,
) -> Dict[str, AgentState]:
    out: Dict[str, AgentState] = {}
    for agent_id in sorted(states):
        old = states[agent_id]
        action = actions[agent_id]
        vx = float(action["vx"])
        vy = float(action["vy"])
        x = min(world_size, max(0.0, old.x + vx * dt_s))
        y = min(world_size, max(0.0, old.y + vy * dt_s))
        out[agent_id] = AgentState(
            agent_id=agent_id,
            x=_q(x),
            y=_q(y),
            goal_x=old.goal_x,
            goal_y=old.goal_y,
            vx=_q(vx),
            vy=_q(vy),
        )
    return out

def verify_run(run_dir: Path) -> Dict[str, Any]:
    path = Path(run_dir) / "timeline.jsonl"
    rows = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line
    ]
    if not rows:
        raise ValueError("empty Danger Room ledger")
    prev = ZERO_HASH
    header: Optional[Dict[str, Any]] = None
    expected_seq = 0
    tick_count = 0
    seen_message_ids: set[str] = set()
    for row in rows:
        if row.get("seq") != expected_seq:
            raise ValueError(f"sequence break at row {expected_seq}")
        if row.get("prev_hash") != prev:
            raise ValueError(f"previous-hash break at row {expected_seq}")
        body = {k: v for k, v in row.items() if k not in {"prev_hash", "hash"}}
        digest = sha256_hex(
            prev.encode("ascii") + canonical_json(body).encode("utf-8")
        )
        if row.get("hash") != digest:
            raise ValueError(f"hash mismatch at row {expected_seq}")
        prev = digest
        expected_seq += 1

        if row.get("kind") == "header":
            header = row
            if row.get("protocol") != PROTOCOL or row.get("schema") != RUN_SCHEMA:
                raise ValueError("unsupported Danger Room ledger")
        elif row.get("kind") == "tick":
            if header is None:
                raise ValueError("tick before header")
            tick = int(row["tick"])
            if tick != tick_count:
                raise ValueError(f"tick sequence break at {tick}")
            dt_ns = int(header["dt_ns"])
            if int(row["virtual_time_ns"]) != tick * dt_ns:
                raise ValueError(f"virtual clock mismatch at tick {tick}")
            pre = {
                aid: AgentState(
                    aid,
                    float(state["x"]),
                    float(state["y"]),
                    0.0,
                    0.0,
                    float(state["vx"]),
                    float(state["vy"]),
                )
                for aid, state in row["pre_state"].items()
            }
            expected = _apply_actions(
                pre,
                row["effective_actions"],
                dt_s=dt_ns / 1_000_000_000.0,
                world_size=float(header["world_size"]),
            )
            if _state_map(expected) != row["post_state"]:
                raise ValueError(f"world transition mismatch at tick {tick}")

            for request in row.get("requests", {}).values():
                for message in request.get("inbox", []):
                    if message.get("message_id") not in seen_message_ids:
                        raise ValueError(
                            f"inbox references unknown message at tick {tick}"
                        )

            for message in row.get("messages_emitted", []):
                message_id = str(message.get("message_id", ""))
                message_body = {
                    "from": message.get("from"),
                    "sent_tick": message.get("sent_tick"),
                    "payload": message.get("payload"),
                    "causal_parents": message.get("causal_parents", []),
                }
                if message_id != sha256_hex(
                    canonical_json(message_body).encode("utf-8")
                ):
                    raise ValueError(f"message identity mismatch at tick {tick}")
                if message_id in seen_message_ids:
                    raise ValueError(f"duplicate message identity at tick {tick}")
                if any(
                    parent not in seen_message_ids
                    for parent in message_body["causal_parents"]
                ):
                    raise ValueError(f"unknown causal parent at tick {tick}")
                seen_message_ids.add(message_id)

            tick_count += 1

    if header is None:
        raise ValueError("missing header")
    if rows[-1].get("kind") != "footer":
        raise ValueError("missing footer")
    if int(rows[-1]["ticks_completed"]) != tick_count:
        raise ValueError("footer tick count mismatch")
    return {
        "status": "PASS",
        "run_id": header["run_id"],
        "ticks": tick_count,
        "final_chain_hash": prev,
    }

@dataclass(frozen=True)
class Scenario:
    name: str
    agent_count: int = 4
    ticks: int = 200
    dt_ns: int = 100_000_000
    world_size: float = 100.0
    max_speed: float = 5.0
    seed: int = 0
    faults: tuple[Fault, ...] = ()

    def as_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "agent_count": self.agent_count,
            "ticks": self.ticks,
            "dt_ns": self.dt_ns,
            "world_size": self.world_size,
            "max_speed": self.max_speed,
            "seed": self.seed,
            "faults": [fault.as_dict() for fault in self.faults],
        }

    @property
    def fingerprint(self) -> str:
        return "sc_" + sha256_hex(canonical_json(self.as_dict()).encode())[:24]

    def affinity_context(self) -> Dict[str, Any]:
        return {
            "agent_count": self.agent_count,
            "dt_ns": self.dt_ns,
            "world_size": self.world_size,
            "max_speed": self.max_speed,
            "fault_kinds": sorted({fault.kind for fault in self.faults}),
        }

    @property
    def affinity_key(self) -> str:
        body = canonical_json(self.affinity_context()).encode()
        return "af_" + sha256_hex(body)[:24]

def _fault_from_dict(value: Mapping[str, Any]) -> Fault:
    return Fault(
        kind=str(value["kind"]),
        start_tick=int(value["start_tick"]),
        end_tick=int(value["end_tick"]),
        agents=tuple(value.get("agents", ())),
        groups=tuple(tuple(group) for group in value.get("groups", ())),
    )

def scenario_from_dict(value: Mapping[str, Any]) -> Scenario:
    return Scenario(
        name=str(value["name"]),
        agent_count=int(value.get("agent_count", 4)),
        ticks=int(value.get("ticks", 200)),
        dt_ns=int(value.get("dt_ns", 100_000_000)),
        world_size=float(value.get("world_size", 100.0)),
        max_speed=float(value.get("max_speed", 5.0)),
        seed=int(value.get("seed", 0)),
        faults=tuple(_fault_from_dict(item) for item in value.get("faults", ())),
    )

def promote_scenario(
    scenario: Scenario,
    *,
    curriculum_dir: Path,
    source_run_id: str,
    reason: str,
) -> Path:
    """Add a witnessed case to the deterministic regression curriculum."""
    curriculum_dir = Path(curriculum_dir)
    curriculum_dir.mkdir(parents=True, exist_ok=True)
    body = {
        "schema": "danger-school-scenario@1",
        "authority": "none",
        "admission_state": "regression_candidate",
        "scenario": scenario.as_dict(),
        "scenario_fingerprint": scenario.fingerprint,
        "affinity_key": scenario.affinity_key,
        "source_run_id": source_run_id,
        "reason": reason,
    }
    path = curriculum_dir / f"{scenario.fingerprint}.json"
    encoded = json.dumps(body, sort_keys=True, indent=2) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") != encoded:
        raise ValueError("scenario fingerprint collision or conflicting provenance")
    path.write_text(encoded, encoding="utf-8", newline="\n")
    return path

def load_curriculum(curriculum_dir: Path) -> list[Scenario]:
    scenarios = []
    for path in sorted(Path(curriculum_dir).glob("sc_*.json")):
        body = json.loads(path.read_text(encoding="utf-8"))
        scenarios.append(scenario_from_dict(body["scenario"]))
    return scenarios
