import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse

from store import RUNS_DIR, SAMPLE_ID, find_recording, list_recordings, read_events, replay_delays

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
