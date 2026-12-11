import json
from datetime import datetime
from pathlib import Path

API_DIR = Path(__file__).resolve().parent
RUNS_DIR = API_DIR / "runs"
GOLDEN_DIR = RUNS_DIR / "golden"
SAMPLE_FILE = API_DIR.parent / "contract" / "fixtures" / "sample-run.jsonl"
SAMPLE_ID = "sample"


def find_recording(run_id: str) -> Path | None:
    if run_id == SAMPLE_ID:
        return SAMPLE_FILE if SAMPLE_FILE.exists() else None
    if not run_id or "/" in run_id or ".." in run_id:
        return None
    for d in (RUNS_DIR, GOLDEN_DIR):
        p = d / f"{run_id}.jsonl"
        if p.is_file():
            return p
    return None


def read_events(path: Path) -> list[dict]:
    events = []
    for line in path.read_text().splitlines():
        if line.strip():
            events.append(json.loads(line))
    return events


def list_recordings() -> list[dict]:
    items: list[tuple[str, Path, str]] = []
    if SAMPLE_FILE.exists():
        items.append((SAMPLE_ID, SAMPLE_FILE, "sample"))
    for d, kind in ((RUNS_DIR, "run"), (GOLDEN_DIR, "golden")):
        if d.is_dir():
            for p in sorted(d.glob("*.jsonl")):
                items.append((p.stem, p, kind))
    out = []
    for run_id, p, kind in items:
        try:
            events = read_events(p)
        except (OSError, json.JSONDecodeError):
            continue
        if not events:
            continue
        started = events[0]
        last = events[-1]
        out.append(
            {
                "run_id": run_id,
                "kind": kind,
                "rfp_name": started.get("rfp_name"),
                "mode": started.get("mode"),
                "started_at": started.get("ts"),
                "events": len(events),
                "status": last.get("status") if last.get("type") == "run.finished" else "running",
            }
        )
    return out


def parse_ts(ts: str) -> float:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


def replay_delays(events: list[dict], speed: float) -> list[float]:
    delays = [0.0]
    for prev, cur in zip(events, events[1:]):
        gap = max(0.0, parse_ts(cur["ts"]) - parse_ts(prev["ts"]))
        delays.append(min(gap, 3.0) / speed)
    return delays
