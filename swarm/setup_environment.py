"""
Create the cloud Environment that the Deal Desk session runs in.

Safe to run multiple times: if `.environment_id` already exists, it is reused.

Usage:
    python setup_environment.py
"""

from client import ENVIRONMENT_ID_FILE, get_client


def main() -> None:
    if ENVIRONMENT_ID_FILE.exists():
        existing = ENVIRONMENT_ID_FILE.read_text().strip()
        print(f"Environment already exists: {existing}")
        print("(remove swarm/.environment_id if you want to provision a new one)")
        return

    client = get_client()
    environment = client.beta.environments.create(
        name="houss-deal-desk-env",
        config={
            "type": "cloud",
            "networking": {"type": "unrestricted"},
        },
    )
    ENVIRONMENT_ID_FILE.write_text(environment.id)
    print(f"Environment created: {environment.id}")


if __name__ == "__main__":
    main()
