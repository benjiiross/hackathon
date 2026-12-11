import asyncio
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from store import API_DIR, RUNS_DIR

REPO = API_DIR.parent
SWARM = REPO / "swarm"
DEFAULT_RFP = SWARM / "synthetic-data" / "rfp-acme-corp.md"
SUPPORTING = [SWARM / "synthetic-data" / "past-wins.json", SWARM / "synthetic-data" / "product-overview.md"]
BETA = "managed-agents-2026-04-01"


def agent_id(name: str | None) -> str:
    n = (name or "").lower()
    if "pricing" in n:
        return "pricing"
    if "legal" in n:
        return "legal"
    if "technical" in n:
        return "technical_fit"
    if "competitive" in n:
        return "competitive"
    if "enforcer" in n:
        return "enforcer"
    return "coordinator"


class EventMapper:
    """Maps Managed Agents session events to contract payloads (no envelope)."""

    def __init__(self) -> None:
        self.spawned: set[str] = {"coordinator"}

    def _spawn(self, a: str) -> list[dict]:
        if a in self.spawned:
            return []
        self.spawned.add(a)
        return [{"type": "agent.spawned", "agent": a}]

    def map(self, event) -> list[dict]:
        t = getattr(event, "type", "")
        out: list[dict] = []
        if t == "session.thread_created":
            a = agent_id(getattr(event, "agent_name", None))
            out += self._spawn(a)
        elif t == "session.thread_status_running":
            a = agent_id(getattr(event, "agent_name", None))
            out += self._spawn(a)
            out.append({"type": "agent.status", "agent": a, "status": "working"})
        elif t == "agent.thread_message_sent":
            to = agent_id(getattr(event, "to_agent_name", None))
            out += self._spawn(to)
            out.append({"type": "message.sent", "from": "coordinator", "to": to, "summary": self._summary(event, f"Task for {to}")})
        elif t == "agent.thread_message_received":
            frm = agent_id(getattr(event, "from_agent_name", None))
            out += self._spawn(frm)
            out.append({"type": "message.received", "from": frm, "to": "coordinator", "summary": self._summary(event, f"Reply from {frm}")})
            out.append({"type": "agent.status", "agent": frm, "status": "done"})
        elif t == "agent.message":
            a = agent_id(getattr(event, "agent_name", None))
            for block in getattr(event, "content", None) or []:
                text = getattr(block, "text", None)
                if getattr(block, "type", None) == "text" and text:
                    out.append({"type": "agent.text", "agent": a, "delta": text})
        elif t == "agent.tool_use":
            a = agent_id(getattr(event, "agent_name", None))
            out.append({"type": "tool.used", "agent": a, "tool": getattr(event, "name", None) or "tool"})
        return out

    @staticmethod
    def _summary(event, default: str) -> str:
        parts = []
        for block in getattr(event, "content", None) or []:
            text = getattr(block, "text", None)
            if text:
                parts.append(text)
        s = " ".join(" ".join(parts).split())
        return (s[:137] + "...") if len(s) > 140 else (s or default)


class Run:
    def __init__(self, run_id: str, rfp_name: str) -> None:
        self.run_id = run_id
        self.rfp_name = rfp_name
        self.history: list[dict] = []
        self.subscribers: list[asyncio.Queue] = []
        self.finished = False
        self.seq = 0
        self.t0 = time.monotonic()
        RUNS_DIR.mkdir(parents=True, exist_ok=True)
        self.path = RUNS_DIR / f"{run_id}.jsonl"

    def emit(self, payload: dict) -> None:
        self.seq += 1
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
        event = {"v": 1, "run_id": self.run_id, "seq": self.seq, "ts": ts, **payload}
        self.history.append(event)
        with self.path.open("a") as f:
            f.write(json.dumps(event) + "\n")
        for q in self.subscribers:
            q.put_nowait(event)
        if event["type"] == "run.finished":
            self.finished = True
            for q in self.subscribers:
                q.put_nowait(None)

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        for e in self.history:
            q.put_nowait(e)
        if self.finished:
            q.put_nowait(None)
        else:
            self.subscribers.append(q)
        return q


RUNS: dict[str, Run] = {}


def check_ready() -> str | None:
    for f in (SWARM / ".coordinator_id", SWARM / ".environment_id"):
        if not f.exists():
            return f"Missing {f.relative_to(REPO)}. Run the swarm setup scripts (swarm/README.md) first."
    return None


def build_message(rfp_text: str) -> str:
    blocks = [f"=====  DOCUMENT: rfp.md  =====\n{rfp_text}"]
    for p in SUPPORTING:
        if p.exists():
            blocks.append(f"=====  DOCUMENT: {p.name}  =====\n{p.read_text()}")
    return (
        "An RFP has just landed. Please run the standard Deal Desk process:\n"
        "1. Read the RFP yourself.\n2. Delegate to all four specialists in parallel.\n"
        "3. Synthesise their replies.\n"
        "4. Produce the final proposal response as a branded Word document and a deck.\n\n"
        "Move fast, the RFP deadline is real.\n\n" + "\n\n".join(blocks)
    )


def _drive(run: Run, rfp_text: str, loop: asyncio.AbstractEventLoop) -> None:
    from anthropic import Anthropic

    load_dotenv(REPO / ".env")
    client = Anthropic()
    session = client.beta.sessions.create(
        agent=(SWARM / ".coordinator_id").read_text().strip(),
        environment_id=(SWARM / ".environment_id").read_text().strip(),
        title=f"Deal Desk: {run.rfp_name}",
    )
    mapper = EventMapper()

    def emit(p: dict) -> None:
        loop.call_soon_threadsafe(run.emit, p)

    emit({"type": "agent.spawned", "agent": "coordinator"})
    emit({"type": "agent.status", "agent": "coordinator", "status": "working"})
    with client.beta.sessions.events.stream(session.id) as stream:
        client.beta.sessions.events.send(
            session.id,
            events=[{"type": "user.message", "content": [{"type": "text", "text": build_message(rfp_text)}]}],
        )
        for event in stream:
            for p in mapper.map(event):
                emit(p)
            if getattr(event, "type", "") == "session.status_idle":
                break
    out_dir = RUNS_DIR / run.run_id
    files = client.beta.files.list(scope_id=session.id, betas=[BETA])
    for f in files.data:
        suffix = Path(f.filename).suffix.lower().lstrip(".")
        if suffix not in ("docx", "pptx"):
            continue
        out_dir.mkdir(parents=True, exist_ok=True)
        client.beta.files.download(f.id).write_to_file(str(out_dir / f.filename))
        emit({"type": "artifact.ready", "kind": suffix, "name": f.filename, "url": f"/api/runs/{run.run_id}/artifacts/{f.filename}"})


async def run_live(run: Run, rfp_text: str) -> None:
    loop = asyncio.get_running_loop()
    run.emit({"type": "run.started", "rfp_name": run.rfp_name, "mode": "live"})
    status, error = "ok", None
    try:
        await asyncio.to_thread(_drive, run, rfp_text, loop)
        await asyncio.sleep(0.05)
    except Exception as e:  # noqa: BLE001
        status, error = "error", f"{type(e).__name__}: {e}"[:500]
    await asyncio.sleep(0.05)
    payload = {"type": "run.finished", "status": status, "duration_ms": int((time.monotonic() - run.t0) * 1000)}
    if error:
        payload["error"] = error
    run.emit(payload)
