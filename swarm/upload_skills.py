"""
Upload each skill in skills/ via the Skills API and attach to the right
specialist agent.

Uses `files_from_dir` (from anthropic.lib) to package the skill directory.
Each skill bundle must contain a SKILL.md at its root with proper YAML
frontmatter (`name` and `description`).

Usage:
    python upload_skills.py
"""

from pathlib import Path

from anthropic.lib import files_from_dir

from client import SKILL_IDS_FILE, SPECIALIST_IDS_FILE, SWARM_DIR, get_client, read_json, write_json


# Map skill directory name → agent key that should get it.
# None = upload only; create_coordinator.py attaches it to the coordinator
# (the coordinator does not exist yet when this script runs).
# A skill can go to several agents (the Enforcer checks pricing and product claims).
SKILL_TO_SPECIALIST = {
    "pricing-playbook": ["pricing", "enforcer"],
    "legal-checklist":  ["legal"],
    "competitive-intel": ["competitive"],
    "product-overview": ["technical_fit", "enforcer"],
    "enforcer-rubric": ["enforcer"],
    "houss-brand": [],
}


def _as_dict(skill) -> dict:
    return skill if isinstance(skill, dict) else skill.model_dump(exclude_none=True)


def main() -> None:
    client = get_client()

    specialist_ids = read_json(SPECIALIST_IDS_FILE)
    if not specialist_ids:
        raise SystemExit("Run create_specialists.py first.")

    # List existing custom skills so we can detect and reuse any prior uploads.
    # Skills API enforces unique display_title, so retrying with the same title
    # would otherwise fail. Idempotent retry is essential for hackathon dev loops.
    print("Checking for existing skills...")
    existing_by_title: dict[str, str] = {}
    for page in client.beta.skills.list(source="custom"):
        existing_by_title[page.display_title] = page.id

    uploaded: dict[str, str] = {}

    for skill_name, specialist_keys in SKILL_TO_SPECIALIST.items():
        skill_dir = SWARM_DIR / "skills" / skill_name
        if not (skill_dir / "SKILL.md").exists():
            print(f"  Skipping {skill_name} — no SKILL.md found")
            continue

        display_title = skill_name.replace("-", " ").title()

        # 1. Upload the skill (or reuse if one already exists with this title)
        if display_title in existing_by_title:
            skill_id = existing_by_title[display_title]
            print(f"Reusing existing skill: {skill_name} ({skill_id})")
            uploaded[skill_name] = skill_id
        else:
            print(f"Uploading skill: {skill_name}...")
            skill = client.beta.skills.create(
                display_title=display_title,
                files=files_from_dir(str(skill_dir)),
            )
            uploaded[skill_name] = skill.id
            print(f"  -> {skill.id}")

        # 2. Attach to each matching agent by updating its skills array
        skill_id = uploaded[skill_name]
        if not specialist_keys:
            print("  uploaded only (create_coordinator.py attaches it to the coordinator)")
        for specialist_key in specialist_keys:
            if specialist_key not in specialist_ids:
                print(f"  agent `{specialist_key}` not created yet, skipping (run create_specialists.py)")
                continue
            specialist_id = specialist_ids[specialist_key]
            print(f"  attaching to `{specialist_key}` ({specialist_id})...")

            current = client.beta.agents.retrieve(specialist_id)
            existing = [_as_dict(sk) for sk in (current.skills or [])]
            # Avoid duplicate attachment on re-run
            if any(sk.get("skill_id") == skill_id for sk in existing):
                print("  already attached ✓ (skipping)")
                continue
            client.beta.agents.update(
                specialist_id,
                version=current.version,
                skills=existing + [{"type": "custom", "skill_id": skill_id, "version": "latest"}],
            )
            print("  attached ✓")

    write_json(SKILL_IDS_FILE, {**read_json(SKILL_IDS_FILE, {}), **uploaded})
    print(f"\nUploaded {len(uploaded)} skills and attached them to specialists.")
    print("Next: python run_deal_desk.py")


if __name__ == "__main__":
    main()
