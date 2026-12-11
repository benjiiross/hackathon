#!/usr/bin/env python3
"""Validate a .jsonl recording against contract/events.md. Usage: validate.py [file.jsonl]"""
import json
import re
import sys
from pathlib import Path

AGENTS = {"coordinator", "pricing", "legal", "technical_fit", "competitive", "enforcer"}
TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")
STATUSES = {"idle", "thinking", "working", "waiting", "done", "rejected"}
ENVELOPE = {"v", "run_id", "seq", "ts", "type"}


def nes(x):
    return isinstance(x, str) and x != ""


def is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def agent(x):
    return x in AGENTS


# type -> (required fields with validators, optional fields)
SPEC = {
    "run.started": ({"rfp_name": nes, "mode": lambda x: x in ("live", "replay")}, {}),
    "agent.spawned": ({"agent": agent}, {}),
    "agent.status": ({"agent": agent, "status": lambda x: x in STATUSES}, {}),
    "message.sent": ({"from": agent, "to": agent, "summary": lambda x: isinstance(x, str) and 1 <= len(x) <= 140}, {}),
    "agent.text": ({"agent": agent, "delta": nes}, {}),
    "tool.used": ({"agent": agent, "tool": nes}, {}),
    "enforcer.verdict": (
        {
            "round": lambda x: is_int(x) and x >= 1,
            "verdict": lambda x: x in ("SHIP_IT", "REVISE", "STOP"),
            "culprits": lambda x: isinstance(x, list) and all(agent(a) for a in x),
            "reasons": lambda x: isinstance(x, list) and all(nes(a) for a in x),
        },
        {},
    ),
    "artifact.ready": ({"kind": lambda x: x in ("docx", "pptx"), "name": nes, "url": nes}, {}),
    "run.finished": (
        {"status": lambda x: x in ("ok", "error"), "duration_ms": lambda x: is_int(x) and x >= 0},
        {"error": lambda x: isinstance(x, str)},
    ),
}
SPEC["message.received"] = SPEC["message.sent"]


def validate(path):
    errors = []
    events = []
    for n, line in enumerate(Path(path).read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            events.append((n, json.loads(line)))
        except json.JSONDecodeError as e:
            errors.append(f"line {n}: invalid JSON ({e})")
    if not events:
        errors.append("no events")
        return errors
    run_id = events[0][1].get("run_id")
    prev_ts = None
    for i, (n, ev) in enumerate(events, 1):
        def err(msg):
            errors.append(f"line {n}: {msg}")

        if not isinstance(ev, dict):
            err("not an object")
            continue
        if ev.get("v") != 1:
            err("v must be 1")
        if not nes(ev.get("run_id")) or ev.get("run_id") != run_id:
            err("run_id must be non-empty and constant")
        if ev.get("seq") != i or not is_int(ev.get("seq")):
            err(f"seq must be {i}, got {ev.get('seq')!r}")
        ts = ev.get("ts")
        if not isinstance(ts, str) or not TS_RE.match(ts):
            err(f"bad ts {ts!r}")
        else:
            if prev_ts and ts < prev_ts:
                err("ts decreases")
            prev_ts = ts
        t = ev.get("type")
        if t not in SPEC:
            err(f"unknown type {t!r}")
            continue
        req, opt = SPEC[t]
        for k, check in req.items():
            if k not in ev:
                err(f"{t}: missing {k}")
            elif not check(ev[k]):
                err(f"{t}: invalid {k}={ev[k]!r}")
        for k in ev:
            if k in ENVELOPE or k in req:
                continue
            if k in opt:
                if not opt[k](ev[k]):
                    err(f"{t}: invalid {k}")
            else:
                err(f"{t}: unexpected key {k}")
        if t == "run.finished" and ev.get("status") == "error" and "error" not in ev:
            err("run.finished error requires error")
        if t == "run.finished" and ev.get("status") == "ok" and "error" in ev:
            err("error only allowed with status error")
        if t == "enforcer.verdict" and ev.get("verdict") == "SHIP_IT" and ev.get("culprits"):
            err("SHIP_IT must have empty culprits")
    if events[0][1].get("type") != "run.started":
        errors.append("first event must be run.started")
    if events[-1][1].get("type") != "run.finished":
        errors.append("last event must be run.finished")
    seen = set()
    for n, ev in events:
        if isinstance(ev, dict):
            if ev.get("type") == "agent.spawned":
                seen.add(ev.get("agent"))
            for k in ("agent", "from", "to"):
                a = ev.get(k)
                if a in AGENTS and a not in seen and a != "coordinator" and ev.get("type") != "run.started":
                    errors.append(f"line {n}: {a} mentioned before agent.spawned")
                    seen.add(a)
    return errors


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).parent / "fixtures" / "sample-run.jsonl")
    errs = validate(target)
    for e in errs:
        print(e)
    print(f"{target}: {'OK' if not errs else str(len(errs)) + ' error(s)'}")
    sys.exit(1 if errs else 0)
