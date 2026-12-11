"""
One command to stand up the whole swarm: environment, specialists, skills,
coordinator, in that order.

Safe to re-run: saved IDs (.environment_id, .specialist_ids.json, .skill_ids.json,
.coordinator_id) are reused and agents/skills are updated in place.

Usage (from the repo root):
    python swarm/bootstrap.py
"""

import subprocess
import sys

from client import SWARM_DIR, get_client

STEPS = [
    "setup_environment.py",
    "create_specialists.py",
    "upload_skills.py",
    "create_coordinator.py",
]


def main() -> None:
    get_client()  # fail fast, with a clear message, if the API key is missing
    for step in STEPS:
        print(f"\n=== {step} ===", flush=True)
        result = subprocess.run([sys.executable, str(SWARM_DIR / step)], cwd=SWARM_DIR)
        if result.returncode != 0:
            raise SystemExit(f"{step} failed (exit code {result.returncode}). Fix it and re-run bootstrap.py.")
    print("\nSwarm ready. Next: python swarm/run_deal_desk.py")


if __name__ == "__main__":
    main()
