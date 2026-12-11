"""
Shared helpers for every swarm script.

- `get_client()` returns an Anthropic client that ALWAYS sends the Managed Agents
  beta header, so no script can forget it.
- Saved IDs (.environment_id, .specialist_ids.json, ...) live in swarm/, next to
  this file, whatever the current working directory is.
- Models are defined once here.
"""

import json
import os
from pathlib import Path

from anthropic import Anthropic

BETA = "managed-agents-2026-04-01"

COORDINATOR_MODEL = "claude-opus-5-5"
SPECIALIST_MODEL = "claude-sonnet-5-5"

SWARM_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = SWARM_DIR / "outputs"

ENVIRONMENT_ID_FILE = SWARM_DIR / ".environment_id"
SPECIALIST_IDS_FILE = SWARM_DIR / ".specialist_ids.json"
SKILL_IDS_FILE = SWARM_DIR / ".skill_ids.json"
COORDINATOR_ID_FILE = SWARM_DIR / ".coordinator_id"
LAST_SESSION_FILE = SWARM_DIR / ".last_session_id"


def load_env_file() -> None:
    """Best-effort load of the repo-root .env (the starter only read the shell env)."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv(SWARM_DIR.parent / ".env")


def get_client() -> Anthropic:
    load_env_file()
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise SystemExit("Set ANTHROPIC_API_KEY (shell env or repo-root .env) before running.")
    return Anthropic(api_key=api_key, default_headers={"anthropic-beta": BETA})


def read_json(path: Path, default=None):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
