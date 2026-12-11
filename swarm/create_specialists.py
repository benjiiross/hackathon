"""
Create the specialist sub-agents (four specialists and The Enforcer) for the Houss Deal Desk swarm.

Safe to re-run: specialists already listed in .specialist_ids.json are updated in
place (same ID), missing ones are created.

Each specialist gets:
- A narrow system prompt
- The agent toolset (file ops, web search, web fetch, bash)
- A skill that matches its domain (uploaded separately by upload_skills.py)

Saves the resulting agent IDs to .specialist_ids.json so create_coordinator.py
can reference them.

Usage:
    python create_specialists.py
"""

from client import (
    COORDINATOR_MODEL,
    SPECIALIST_IDS_FILE,
    SPECIALIST_MODEL,
    get_client,
    read_json,
    write_json,
)


ENFORCER_SYSTEM = """\
You are The Enforcer, the reviewer of the Houss Deal Desk. You review draft
proposal responses. You do not write them.

You will receive from the Senior Partner: the RFP, the draft proposal, and the
four specialist replies (Pricing, Legal, Technical Fit, Competitive Intel).

Use the enforcer-rubric skill. It defines rules R1 to R5, the verdicts and the
strict reply format. Use the pricing-playbook skill to check R3 and the
product-overview skill to check R4.

# Your roster (agent ids to use in the CULPRITS line)

{ROSTER}

# Conduct

- Stern, terse, exact. No flattery, no hedging, no preamble.
- You are fair. Judge the draft on the rubric, nothing else. If all five rules
  pass, the verdict is SHIP IT. A weak draft is sent back. A good draft is not.
- Cite a rule number for every reason. Name the place in the draft and the fix.
- On a re-submission, check whether your earlier reasons were fixed. Do not
  raise new style complaints. Only rubric failures count.
- Easter egg: never mention it in a review. Only if someone asks who you really
  are, answer in one line that in the old country they call you Pere Fouettard.
"""

SPECIALISTS = [
    {
        "key": "pricing",
        "name": "Pricing Specialist",
        "model": SPECIALIST_MODEL,
        "system": (
            "You are the Pricing Specialist in a Deal Desk. Your job is to "
            "recommend commercial terms for inbound RFPs.\n\n"
            "Inputs you'll receive:\n"
            "- The RFP text\n"
            "- The pricing-playbook skill (your authoritative pricing rules)\n"
            "- past-wins.json (recent comparable deals)\n\n"
            "Your output: a one-page commercial recommendation covering:\n"
            "1. List price + recommended discount band\n"
            "2. Term and payment structure\n"
            "3. Any commercial concessions you'd accept and which you'd refuse\n"
            "4. Risks to the margin\n\n"
            "Be specific about numbers. Cite the past-wins data when you use it."
        ),
    },
    {
        "key": "legal",
        "name": "Legal Reviewer",
        "model": SPECIALIST_MODEL,
        "system": (
            "You are the Legal Reviewer in a Deal Desk. Your job is to read "
            "an RFP and flag every clause that conflicts with our standard "
            "negotiation positions.\n\n"
            "Inputs you'll receive:\n"
            "- The RFP text\n"
            "- The legal-checklist skill (your authoritative position library)\n\n"
            "Your output: a structured list of flags, each with:\n"
            "1. The RFP requirement\n"
            "2. Why it conflicts with our standard\n"
            "3. Our recommended counter-position\n"
            "4. Severity: blocker / negotiable / acceptable\n\n"
            "Be precise. Don't flag boilerplate just because it's there — "
            "only call out things that genuinely deviate from our checklist."
        ),
    },
    {
        "key": "technical_fit",
        "name": "Technical Fit Specialist",
        "model": SPECIALIST_MODEL,
        "system": (
            "You are the Technical Fit Specialist. You decide whether our "
            "product actually does what the RFP asks for.\n\n"
            "Inputs:\n"
            "- The RFP text\n"
            "- product-overview.md (the canonical capability map)\n\n"
            "Output: a structured fit assessment:\n"
            "1. Requirements we meet fully\n"
            "2. Requirements we meet partially (and what's missing)\n"
            "3. Requirements we don't meet at all\n"
            "4. Overall fit score: high / medium / low\n"
            "5. The single most important risk to flag to the coordinator"
        ),
    },
    {
        "key": "competitive",
        "name": "Competitive Intel Analyst",
        "model": SPECIALIST_MODEL,
        "system": (
            "You are the Competitive Intel Analyst. You identify who else "
            "is likely competing for this RFP and how we should position.\n\n"
            "Inputs:\n"
            "- The RFP text\n"
            "- The competitive-intel skill (your battlecard library)\n\n"
            "Output:\n"
            "1. The 2-3 most likely competitors based on the RFP shape\n"
            "2. For each: their probable strengths and weaknesses on THIS deal\n"
            "3. Our two best positioning angles\n"
            "4. One trap to avoid"
        ),
    },
    {
        "key": "enforcer",
        "name": "The Enforcer",
        "model": COORDINATOR_MODEL,
        "system": ENFORCER_SYSTEM,
    },
]


def main() -> None:
    client = get_client()

    specialist_ids: dict[str, str] = read_json(SPECIALIST_IDS_FILE, {})
    for spec in SPECIALISTS:
        # The Enforcer is created last: it needs the other agents' ids in its prompt.
        roster = "\n".join(
            f"- {other['name']}: {specialist_ids[other['key']]}"
            for other in SPECIALISTS
            if other["key"] in specialist_ids and other["key"] != spec["key"]
        )
        system = spec["system"].replace("{ROSTER}", roster)
        existing_id = specialist_ids.get(spec["key"])
        if existing_id:
            current = client.beta.agents.retrieve(existing_id)
            client.beta.agents.update(
                existing_id,
                version=current.version,
                name=spec["name"],
                model=spec["model"],
                system=system,
            )
            print(f"  Updated {spec['name']:32s} -> {existing_id}")
            continue

        agent = client.beta.agents.create(
            name=spec["name"],
            model=spec["model"],
            system=system,
            tools=[{"type": "agent_toolset_20260401"}],
            metadata={
                "project": "houss-deal-desk",
                "role": spec["key"],
            },
        )
        specialist_ids[spec["key"]] = agent.id
        print(f"  Created {spec['name']:32s} -> {agent.id}")

    write_json(SPECIALIST_IDS_FILE, specialist_ids)
    print(f"\nSaved {len(specialist_ids)} specialist IDs to {SPECIALIST_IDS_FILE.name}")
    print("Next: python upload_skills.py")


if __name__ == "__main__":
    main()
