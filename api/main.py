import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse

import uuid
from pathlib import Path

import live
from store import RUNS_DIR, SAMPLE_ID, find_recording, list_recordings, read_events, replay_delays

UPLOADS_DIR = Path(__file__).resolve().parent / "uploads"

CONTENT_TYPES = {
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}

app = FastAPI(title="Houss Deal Desk API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/runs")
async def start_run(request: Request, background: BackgroundTasks) -> dict[str, str]:
    rfp_name, rfp_text = "Acme Corp Enterprise Data Platform", live.DEFAULT_RFP.read_text()
    if request.headers.get("content-type", "").startswith("multipart/form-data"):
        form = await request.form()
        upload = form.get("rfp")
        if upload is not None and hasattr(upload, "read"):
            fname = Path(upload.filename or "").name
            if Path(fname).suffix.lower() not in (".md", ".txt"):
                raise HTTPException(400, "rfp must be a .md or .txt file")
            data = await upload.read()
            if len(data) > 200 * 1024:
                raise HTTPException(400, "rfp must be at most 200 KB")
            try:
                rfp_text = data.decode("utf-8")
            except UnicodeDecodeError:
                raise HTTPException(400, "rfp must be UTF-8 text")
            rfp_name = fname
            UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
            (UPLOADS_DIR / f"{uuid.uuid4().hex[:8]}-{fname}").write_text(rfp_text)
    problem = live.check_ready()
    if problem:
        raise HTTPException(409, problem)
    run_id = uuid.uuid4().hex[:8]
    run = live.Run(run_id, rfp_name)
    live.RUNS[run_id] = run
    background.add_task(live.run_live, run, rfp_text)
    return {"run_id": run_id}


@app.get("/api/runs")
def runs() -> list[dict]:
    return list_recordings()


def sse(event: dict) -> str:
    return f"data: {json.dumps(event)}\n\n"


async def replay_stream(events: list[dict], speed: float) -> AsyncIterator[str]:
    for event, delay in zip(events, replay_delays(events, speed)):
        if delay:
            await asyncio.sleep(delay)
        yield sse(event)


@app.get("/api/runs/{run_id}/events")
async def run_events(run_id: str, replay: int = 0, speed: float = 1.0) -> StreamingResponse:
    run = live.RUNS.get(run_id)
    if run is not None and not replay:
        q = run.subscribe()

        async def live_stream() -> AsyncIterator[str]:
            while True:
                event = await q.get()
                if event is None:
                    return
                yield sse(event)

        return StreamingResponse(live_stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
    path = find_recording(run_id)
    if path is None:
        raise HTTPException(404, f"Unknown run {run_id}")
    events = read_events(path)
    speed = min(max(speed, 0.1), 1000.0)
    if replay or run_id == SAMPLE_ID:
        gen = replay_stream(events, speed)
    else:
        gen = replay_stream(events, 1000.0)
    return StreamingResponse(gen, media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@app.get("/api/runs/{run_id}/artifacts/{name}")
def run_artifact(run_id: str, name: str) -> FileResponse:
    if "/" in name or "\\" in name or name.startswith(".") or "/" in run_id or ".." in run_id:
        raise HTTPException(404, "Not found")
    path = RUNS_DIR / run_id / name
    if not path.is_file():
        raise HTTPException(404, f"No artifact {name} for run {run_id}")
    return FileResponse(
        path,
        media_type=CONTENT_TYPES.get(path.suffix.lower(), "application/octet-stream"),
        filename=name,
        content_disposition_type="attachment",
    )
