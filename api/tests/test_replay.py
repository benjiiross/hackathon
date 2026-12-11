import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402

client = TestClient(app)


def test_runs_lists_sample():
    assert any(r["run_id"] == "sample" for r in client.get("/api/runs").json())


def test_sample_replay_streams_all_events():
    r = client.get("/api/runs/sample/events?replay=1&speed=1000")
    frames = [f for f in r.text.split("\n\n") if f.startswith("data: ")]
    assert len(frames) == 80
    assert '"run.finished"' in frames[-1]


def test_artifact_404_and_traversal():
    assert client.get("/api/runs/sample/artifacts/nope.docx").status_code == 404
    assert client.get("/api/runs/sample/artifacts/..%2Fx").status_code == 404
