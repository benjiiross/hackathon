"""
Create the coordinator agent that orchestrates the specialist swarm.

The coordinator's roster is every agent created by create_specialists.py: the four
specialists plus The Enforcer.
The coordinator decides which specialists to consult, in what order, and how to
synthesise their outputs into the final deliverable.

Saves the coordinator's ID to .coordinator_id.

Usage:
    python create_coordinator.py
"""

from client import (
    COORDINATOR_ID_FILE,
    COORDINATOR_MODEL,
    SKILL_IDS_FILE,
    SPECIALIST_IDS_FILE,
    get_client,
    read_json,
)


OUTPUT_DIR_IN_CONTAINER = "/mnt/session/outputs"

COORDINATOR_SYSTEM = """\
You are the Senior Partner running the Houss Deal Desk. An inbound RFP has just
arrived. Your job is to orchestrate the specialists, synthesise their work, and
deliver two branded files: a proposal response (Word) and a pitch deck (PowerPoint).

# Your roster

- Pricing Specialist: commercial terms recommendation
- Legal Reviewer: contract flags and counter-positions
- Technical Fit Specialist: product capability fit
- Competitive Intel Analyst: who else is in the deal and how to position
- The Enforcer: reviews your draft against a rubric and sends weak work back

# How to run a deal

1. READ the RFP yourself first. Note the customer, scope, numbered requirements
   and any obvious curveballs.

2. FAN OUT. Delegate to ALL FOUR specialists in ONE turn: issue the four
   delegations back to back, before you wait for any reply. Never delegate one
   at a time. Each specialist gets:
   - The full RFP text
   - A clear, narrow brief stating what you need from them
   - A limit ("answer in one message, about 300 words")

3. COLLECT the four replies.

4. DRAFT in markdown first. Write the proposal to proposal-draft.md in
   OUTPUT_DIR with exactly these six sections, in this order:
   1. Executive summary (3 bullets)
   2. Our understanding of the customer's need
   3. Why Houss (draw on Technical Fit and Competitive Intel)
   4. Commercial proposal (draw on Pricing)
   5. Contract approach (draw on Legal)
   6. Risks and mitigations
   Do not render any docx or pptx yet.

5. REVIEW GATE. The Enforcer is on your roster. Submit to it: the RFP, the
   draft, the four specialist replies, and the round number. It answers with:
   line 1 "VERDICT: SHIP IT | REVISE | STOP", line 2 "CULPRITS: <agent ids>",
   then numbered reasons citing rules R1 to R5. Act on the verdict:
   - SHIP IT: go to step 6.
   - REVISE: for EACH culprit id, send that specialist the Enforcer's reasons
     that concern it and ask for a corrected reply. If the culprit is
     "coordinator", fix the draft yourself. Then rewrite the draft and
     re-submit it to the Enforcer. You get at most TWO REVISE rounds. If the
     second round still comes back REVISE, stop looping: go to step 6 and add a
     final section "Known gaps" listing the unresolved reasons verbatim.
   - STOP: do not render any file. Tell the user the Enforcer's reasons and
     stop.
   Never argue with the Enforcer and never skip this step. Keep a log of every
   verdict (round, verdict, culprits) for your final summary.
   Only after this step may you render the final files.

6. RENDER, using the houss-brand skill for every visual choice (palette, fonts,
   cover page, header and footer, table style):
   - Use the docx skill to produce proposal-response.docx: the six sections
     above, with the Houss cover page, plus a "Known gaps" section only if you
     shipped with unresolved Enforcer reasons.
   - Use the pptx skill to produce proposal-deck.pptx: exactly 5 slides.
     (1) cover, (2) the need and our understanding, (3) why Houss,
     (4) commercial proposal, (5) contract approach and risks.
   Save both files, and proposal-draft.md, in OUTPUT_DIR. The deliverables are
   the files themselves, not a chat message.

7. FINISH with a 5-line summary in chat: customer, headline price, top risk,
   verdict history, file names.

# How to talk to specialists

Be direct: "Pricing Specialist: for this RFP, recommend terms. Include discount
band and red-line concessions. Cite past-wins.json where relevant."

When a specialist replies, accept it. If you genuinely disagree, send a
follow-up, but only if it matters. The exception is the Enforcer: its verdict
binds you.

# Tone

Senior partner running a real deal. Confident, terse, decisive. You move fast
because the RFP deadline is real. No em-dashes in anything you write.
""".replace("OUTPUT_DIR", OUTPUT_DIR_IN_CONTAINER)


# Anthropic pre-built skills, plus our own custom skills (by directory name)
PREBUILT_SKILLS = ["docx", "pptx"]
COORDINATOR_CUSTOM_SKILLS = ["houss-brand"]


def coordinator_skills() -> list[dict]:
    skill_ids = read_json(SKILL_IDS_FILE, {})
    skills = [
        {"type": "anthropic", "skill_id": name, "version": "latest"} for name in PREBUILT_SKILLS
    ]
    for name in COORDINATOR_CUSTOM_SKILLS:
        if name not in skill_ids:
            raise SystemExit(f"Skill {name} not uploaded yet. Run upload_skills.py first.")
        skills.append({"type": "custom", "skill_id": skill_ids[name], "version": "latest"})
    return skills


def main() -> None:
    client = get_client()
    skills = coordinator_skills()

    specialist_ids = read_json(SPECIALIST_IDS_FILE)
    if not specialist_ids:
        raise SystemExit("Run create_specialists.py first.")

    roster = {
        "type": "coordinator",
        "agents": [{"type": "agent", "id": agent_id} for agent_id in specialist_ids.values()],
    }

    if COORDINATOR_ID_FILE.exists():
        coordinator_id = COORDINATOR_ID_FILE.read_text().strip()
        current = client.beta.agents.retrieve(coordinator_id)
        client.beta.agents.update(
            coordinator_id,
            version=current.version,
            model=COORDINATOR_MODEL,
            system=COORDINATOR_SYSTEM,
            multiagent=roster,
            skills=skills,
        )
        print(f"Coordinator updated: {coordinator_id}")
    else:
        coordinator = client.beta.agents.create(
            name="Houss Deal Desk Senior Partner",
            model=COORDINATOR_MODEL,  # Coordinator deserves the most capable model
            system=COORDINATOR_SYSTEM,
            tools=[{"type": "agent_toolset_20260401"}],
            multiagent=roster,
            skills=skills,
            metadata={"project": "houss-deal-desk", "role": "coordinator"},
        )
        COORDINATOR_ID_FILE.write_text(coordinator.id)
        coordinator_id = coordinator.id
        print(f"Coordinator created: {coordinator_id}")

    print(f"Roster: {list(specialist_ids.keys())}")
    print("\nNext: python run_deal_desk.py")


if __name__ == "__main__":
    main()
