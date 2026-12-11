# Houss Deal Desk: RFP Specialist Swarm

A coordinator agent fans an inbound RFP out to specialist sub-agents in parallel (Pricing, Legal, Technical Fit, Competitive Intel), an Enforcer sends weak work back, and the swarm delivers a branded proposal (docx) and deck (pptx). A live "mission control" web page shows the agents working.

Built on Claude Managed Agents (multi-agent), custom Skills and the pre-built docx/pptx skills. Starter kit: [rosscrooke/specialist-swarm](https://github.com/rosscrooke/specialist-swarm), imported with full history into `swarm/`.

## Plan

Tracking issue: #13. Three lanes, each owning one folder:

| Wave | A: `swarm/` | B: `api/` + `contract/` | C: `web/` |
|---|---|---|---|
| 1 (t=0) | #3 | #1 | #2 |
| 2 | #6 | #4 | #5 |
| 3 | #7 | #8, #9 | #10 |
| 4 | #11 (all) | #11 | #11 |
| stretch | #12 | | |

Rules: the only shared interface is `contract/`; announce changes to it. No edits in another lane's folder without a heads-up. Pull with rebase (`git pull`), small commits, push often.

## Launch

Today (starter, before #3 lands):

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r swarm/requirements.txt
export ANTHROPIC_API_KEY=...   # the starter scripts read the shell env, not .env
cd swarm
python setup_environment.py
python create_specialists.py
python upload_skills.py
python create_coordinator.py
python run_deal_desk.py
```

After #1, #2 and #3 (commands owned by those issues):

```bash
python swarm/bootstrap.py                               # lane A, #3
cd api && ../.venv/bin/uvicorn main:app --reload --port 8000   # lane B, #1
cd web && npm install && npm run dev                    # lane C, #2, http://localhost:3000
cd web && npm run test:e2e                              # Playwright, mock mode
```

## Updating the starter

```bash
git remote add upstream https://github.com/rosscrooke/specialist-swarm.git   # once
git subtree pull --prefix=swarm upstream main
```
