import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402

client = TestClient(app)


def test_rejects_bad_extension_and_size():
    r = client.post("/api/runs", files={"rfp": ("x.pdf", b"hi")})
    assert r.status_code == 400
    r = client.post("/api/runs", files={"rfp": ("x.md", b"a" * (200 * 1024 + 1))})
    assert r.status_code == 400
