# Plan: Houss Deal Desk, RFP Specialist Swarm

Spec: GitHub issues #1 to #12 on benjiiross/hackathon (tracking #13). Task N below is issue #N verbatim.
Execution order: 1, 2, 3, 4, 5, 6, 8, 9, 10, 7, 11, 12.

## Global Constraints

- Firm-agnostic: the vendor is "Houss" (fictional). Never mention any real consulting firm in code, prompts, data or UI.
- Folder ownership: lane A `swarm/`, lane B `api/` + `contract/`, lane C `web/`. A task edits only its lane's folder plus root files its DoD names.
- The event contract in `contract/events.md` (Task 1) is the only interface between api and web. Agent IDs are exactly: coordinator, pricing, legal, technical_fit, competitive, enforcer.
- Models: coordinator and enforcer `claude-opus-5-5`; specialists `claude-sonnet-5-5`.
- Managed Agents API: beta header `managed-agents-2026-04-01`. Before writing any Anthropic SDK code, invoke the `claude-api` skill and follow it for exact SDK shapes (agents, sessions, events, skills, files). Do not guess API shapes.
- Secrets: `ANTHROPIC_API_KEY` lives in the git-ignored repo-root `.env`; Python loads it with python-dotenv. Never print, log or commit it.
- Python: use a venv at repo-root `.venv` (`uv venv && uv pip install -r requirements.txt`). Tests with pytest in `api/tests/` or `swarm/tests/`.
- Web: TanStack Start + TypeScript in `web/`, npm. Playwright specs select elements only by `data-testid`. Mock mode must work with no backend.
- Visual: agents are characters, hand-built inline SVG blobs, our own art; no third-party mascots or brand look.
- Commits: GPG-signed (never `--no-verify`, `--no-gpg-sign`), message ends with `Closes #N` then a blank line and `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Do not push; the controller pushes.
- Live API runs cost money: run the live swarm only when the DoD requires it, and at most the number of runs it states.

## Task 1: [B] Scaffold repo + event contract + fixture

### Goal
Give all three lanes one shared interface on day one, so the swarm, the API and the web can be built in parallel without waiting on each other.

**Sequencing:** wave 1, starts at t=0. Depends on: nothing. Unblocks: #4, #5 (fixture). Target: about 5 min. Commit the fixture as soon as it exists, even before the rest.

### Contract to write in `contract/events.md`
**Envelope** (one JSON object per line / per SSE `data:`):
`{"v":1,"run_id":str,"seq":int,"ts":"ISO-8601 ms","type":str, ...payload}`

**Agent IDs** (fixed): `coordinator`, `pricing`, `legal`, `technical_fit`, `competitive`, `enforcer`

**Event types:**
| type | payload |
|---|---|
| `run.started` | `rfp_name`, `mode: live\|replay` |
| `agent.spawned` | `agent` |
| `agent.status` | `agent`, `status: idle\|thinking\|working\|waiting\|done\|rejected` |
| `message.sent` / `message.received` | `from`, `to`, `summary` (max 140 chars) |
| `agent.text` | `agent`, `delta` |
| `tool.used` | `agent`, `tool` |
| `enforcer.verdict` | `round`, `verdict: SHIP_IT\|REVISE\|STOP`, `culprits: [agent]`, `reasons: [str]` |
| `artifact.ready` | `kind: docx\|pptx`, `name`, `url` |
| `run.finished` | `status: ok\|error`, `duration_ms`, `error?` |

**HTTP:**
- `POST /api/runs` (optional multipart `rfp`) -> `{run_id}`
- `GET /api/runs` -> recorded runs
- `GET /api/runs/{run_id}/events` -> SSE, full history first then live; `?replay=1&speed=N` replays a recording
- `GET /api/runs/{run_id}/artifacts/{name}` -> file

### Definition of Done
- [ ] Repo layout: `swarm/` (starter scripts, `skills/`, `synthetic-data/` copied from rosscrooke/specialist-swarm), `api/`, `web/` (left to #2), `contract/`
- [ ] `contract/events.md` contains the contract above
- [ ] `contract/fixtures/sample-run.jsonl`: a hand-written, valid run of about 60 events with realistic timestamps: 4 specialists spawned within 2 s, their replies, a draft sent to `enforcer`, `enforcer.verdict` REVISE round 1 with `culprits: ["pricing"]`, re-delegation to pricing, SHIP_IT round 2, `artifact.ready` for docx and pptx, `run.finished` ok
- [ ] Every fixture line validates against the contract (a tiny `contract/validate.py` passes)
- [ ] `api/` FastAPI skeleton, `GET /api/health` returns ok, runs with `uvicorn main:app --reload --port 8000`
- [ ] Root `requirements.txt`: anthropic, python-dotenv, fastapi, uvicorn, python-multipart, pyyaml
- [ ] `.env.example` with `ANTHROPIC_API_KEY=`; `.gitignore` covers `.env`, `.venv`, `node_modules`, `outputs/`, `.specialist_ids.json`, `.coordinator_id`, `.environment_id`, `.last_session_id`, `.skill_ids.json`, `api/runs/*` except `api/runs/golden/`
- [ ] README "Launch" section: swarm bootstrap, API, web, Playwright commands


## Task 2: [C] Scaffold TanStack Start app + Playwright

### Goal
A running web app with an end-to-end test harness from minute one, so every UI change is checked by Playwright against a deterministic event stream.

**Sequencing:** wave 1, starts at t=0. Depends on: nothing. Unblocks: #5. Target: about 5 min.

### Definition of Done
- [ ] `web/` TanStack Start app (TypeScript), `npm run dev` serves on http://localhost:3000, dark theme base, 1920x1080 friendly
- [ ] Event-source abstraction `web/src/events/source.ts`: `mock` mode replays `contract/fixtures/sample-run.jsonl` at a speed factor; `sse` mode reads `/api/runs/{id}/events` (proxied to :8000). Mode chosen by `?source=mock&speed=20` or `?run=<id>`
- [ ] Until the fixture lands, mock mode uses a 5-event placeholder in the same format
- [ ] Playwright installed (`@playwright/test`, chromium), `web/playwright.config.ts` starts the dev server, `npm run test:e2e` runs headless
- [ ] Smoke spec `web/tests/smoke.spec.ts`: page loads in mock mode, the `run.finished` marker (`data-testid="run-status"` = `finished`) appears
- [ ] Specs select elements via `data-testid` only (convention written in `web/tests/README.md`)


## Task 3: [A] Port starter: Houss rename, Claude 5 models, one-command bootstrap

### Goal
A clean, re-runnable swarm on our repo that already works end to end with the starter's 4 specialists, so the API lane can stream real events.

**Sequencing:** wave 1, starts at t=0 (only needs the starter files, can copy them itself if #1 is not merged yet). Depends on: nothing. Unblocks: #6, real-run testing of #4. Target: about 8 min.

### Definition of Done
- [ ] Vendor renamed: `rg -i 'bts' swarm/` returns nothing; vendor is "Houss" in RFP, skills, prompts and data
- [ ] Models: coordinator `claude-opus-5-5`, all four specialists `claude-sonnet-5-5`
- [ ] One shared client helper `swarm/client.py` that always sends the `managed-agents-2026-04-01` beta header; every script uses it
- [ ] `python swarm/bootstrap.py` runs environment -> specialists -> skills -> coordinator in order and is safe to re-run (reuses saved IDs)
- [ ] `python swarm/run_deal_desk.py` completes on the Acme RFP: 4 `session.thread_created` events printed, transcript saved in `outputs/`
- [ ] README launch section updated with the bootstrap command


## Task 4: [B] Live run endpoint: normalize Managed Agents events, SSE, record

### Goal
Turn a live coordinator session into the contract event stream the web lane already consumes, and record every run so it can be replayed on stage.

**Sequencing:** wave 2. Depends on: #1. Real-run check needs #3 (build the mapper first against the starter's event names, test live once A is bootstrapped). Unblocks: #8, #9. Target: about 10 min.

### Definition of Done
- [ ] `POST /api/runs` starts a session against `.coordinator_id` in a background task, returns `{run_id}` within 1 s
- [ ] Mapper turns Managed Agents events into contract events: agent names -> agent IDs, `session.thread_created` -> `agent.spawned`, thread status -> `agent.status`, `agent.thread_message_sent/received` -> `message.sent/received` (summary = first 140 chars), `agent.message` text -> `agent.text`, `agent.tool_use` -> `tool.used`, a message from `enforcer` starting with `VERDICT:` -> `enforcer.verdict` (parsed per #7 format)
- [ ] Unknown event types are ignored, never crash the stream
- [ ] `GET /api/runs/{run_id}/events` streams SSE; a late subscriber receives the full history first
- [ ] Every event is appended to `api/runs/{run_id}.jsonl` as it arrives and validates with `contract/validate.py`
- [ ] Any exception ends the stream with `run.finished` `status: error`
- [ ] Checked with `curl -N localhost:8000/api/runs/<id>/events` on a real run


## Task 5: [C] Mission control: the cast and the live board

### Goal
The visual that wins the vote: six agents as characters, visibly working in parallel, with messages flying between them. Readable from the back of a 250-person room.

**Sequencing:** wave 2. Depends on: #2, fixture from #1. Unblocks: #10. Target: about 12 min.

### Definition of Done
- [ ] Route `/` lays out: coordinator in the centre, 4 specialists around it, the Enforcer set apart
- [ ] Each agent is a hand-built inline SVG blob character (our own art, no third-party mascots or brand look) with its own colour and prop: pricing calculator, legal gavel, technical_fit wrench, competitive binoculars, enforcer dark with a switch, coordinator with a headset
- [ ] CSS states driven by `agent.status`: idle still, thinking breathing + three bouncing dots bubble, working, done check badge, rejected shake
- [ ] `message.sent` / `message.received` animate a token travelling between the two characters; hover shows the summary
- [ ] Side timeline: one line per event with timestamp, auto-scrolls
- [ ] `data-testid` on each character (`agent-<id>`) exposing `data-status`
- [ ] Playwright `web/tests/board.spec.ts` (mock mode, speed 20): all 6 characters render; the 4 specialists are all `thinking` at the same time at some point (parallel fan-out visible); timeline has as many lines as fixture events; screenshot saved as test artifact

## Task 6: [A] Coordinator: parallel fan-out, docx + pptx + houss-brand skills

### Goal
The coordinator fans out to all specialists at once and delivers a real branded Word document and deck, the "real deliverable" half of the demo.

**Sequencing:** wave 2. Depends on: #3. Unblocks: #7. Target: about 8 min.

### Definition of Done
- [ ] Coordinator prompt: delegate to all 4 specialists in a single turn, no waiting between them; verified by 4 `session.thread_created` within 10 s
- [ ] Dangling "BTS branding skill" reference removed
- [ ] `swarm/skills/houss-brand/SKILL.md`: palette (hex values), font, cover page, header/footer, table style; uploaded and attached to the coordinator
- [ ] `swarm/skills/product-overview/` built from `product-overview.md`, attached to Technical Fit
- [ ] Anthropic pre-built `docx` and `pptx` skills attached to the coordinator
- [ ] Coordinator writes a markdown draft first and renders docx/pptx only after the review step (hook used by #7)
- [ ] A run on the Acme RFP downloads `proposal-response.docx` (starter's 6 sections) and `proposal-deck.pptx` (5 slides) to `outputs/`, both visibly Houss-branded


## Task 7: [A] The Enforcer: rubric-driven reviewer that sends work back

### Goal
The signature moment: a fifth agent that honestly rejects a weak draft and names the specialist at fault, who is sent back to work.

**Sequencing:** wave 3. Depends on: #6. Unblocks: #11. Target: about 8 min.

### Definition of Done
- [ ] Agent "The Enforcer" (`claude-opus-5-5`) added to the coordinator roster
- [ ] `swarm/skills/enforcer-rubric/SKILL.md` with numbered, checkable rules: R1 every numbered RFP requirement is traced to a draft section; R2 every Legal "blocker" has a counter-position; R3 price and discount sit inside pricing-playbook bands; R4 every capability claim is backed by product-overview; R5 executive summary has exactly 3 bullets
- [ ] Reply format, line 1 `VERDICT: SHIP IT | REVISE | STOP`, line 2 `CULPRITS: <agent ids comma separated>`, then numbered reasons each citing a rule (R1..R5)
- [ ] Coordinator re-delegates to each culprit with the reasons, re-drafts and re-submits; at most 2 REVISE rounds, then ships with a "Known gaps" section
- [ ] No "always reject" instruction anywhere; stern, terse tone; Père Fouettard only as an easter egg in the prompt
- [ ] On the Acme RFP, at least 1 of 3 runs gets a REVISE in round 1 (record which run)


## Task 8: [B] Replay at speed + artifact download

### Goal
Make the stage demo safe: any recorded run replays with its real timing at 1x to 20x, and its docx/pptx can be downloaded, even with no network.

**Sequencing:** wave 3. Depends on: #4. Unblocks: #10 (real data), #11. Target: about 8 min.

### Definition of Done
- [ ] `GET /api/runs` lists recorded runs (id, rfp_name, started_at, duration_ms, had_rejection), golden runs first
- [ ] `GET /api/runs/{run_id}/events?replay=1&speed=N` replays the JSONL with original gaps divided by N (N in 1, 5, 10, 20); `run.started.mode` = `replay`
- [ ] The contract fixture is served as run id `sample`
- [ ] At the end of a live run, session files are downloaded to `api/runs/{run_id}/` and emitted as `artifact.ready` with `url` = `/api/runs/{run_id}/artifacts/{name}`
- [ ] Artifacts endpoint serves docx and pptx with correct content types and `Content-Disposition`
- [ ] Replay works with networking off (no Anthropic call)


## Task 9: [B] Drop-your-own-RFP upload

### Goal
Let a volunteer drop their own RFP on stage and watch the swarm take it on: the hook that makes developers picture their own use case.

**Sequencing:** wave 3, after #8 if one person does both. Depends on: #4. Unblocks: drop zone in #10. Target: about 5 min.

### Definition of Done
- [ ] `POST /api/runs` accepts optional multipart `rfp` (.md or .txt, max 200 KB); without it the Acme RFP is used
- [ ] Uploaded text replaces the RFP in the coordinator's message; `run.started.rfp_name` = uploaded file name
- [ ] Wrong type or oversized file returns 400 with a clear message
- [ ] Uploaded files are not committed (path covered by `.gitignore`)
- [ ] PDF support listed as a follow-up only


## Task 10: [C] Enforcer moment, deliverable reveal, run controls

### Goal
Land the story beats: the Enforcer drags a specialist back to work, the deliverables appear, and anyone can start, drop or replay a run from the page.

**Sequencing:** wave 3. Depends on: #5; real endpoints from #8 and #9 (build in mock mode first). Unblocks: #11. Target: about 12 min.

### Definition of Done
- [ ] On `enforcer.verdict` REVISE: banner "Sent back to work" with the reasons and round number; each culprit shakes and is pulled toward the Enforcer, then returns
- [ ] SHIP_IT: celebration state; STOP: board dims and shows the reason
- [ ] Easter egg: clicking the Enforcer 3 times reveals "a.k.a. Père Fouettard" with a one-line tooltip
- [ ] `artifact.ready` shows download cards for docx and pptx
- [ ] Controls: "Start live run" button; drop zone for .md/.txt posting to `/api/runs` with the text "Houss is a fictional vendor. Don't drop confidential documents."; recorded-runs picker with speed 1x/5x/10x/20x
- [ ] Playwright `web/tests/enforcer.spec.ts` (mock mode, speed 20): REVISE banner appears with culprit `pricing`, `agent-pricing` reaches `data-status=rejected`, then SHIP_IT state, then 2 artifact cards (docx, pptx)
- [ ] Playwright `web/tests/controls.spec.ts`: easter egg after 3 clicks; drop zone rejects a .pdf with a visible message (API mocked with `page.route`); speed picker changes the replay speed


## Task 11: [ALL] Golden runs, end-to-end Playwright, 2-minute rehearsal

### Goal
Walk on stage with a demo that cannot fail: recorded best runs, a full-stack test, and a rehearsed 2-minute script.

**Sequencing:** wave 4, whole team. Depends on: #7, #8, #9, #10. Target: about 8 min.

### Definition of Done
- [ ] At least 2 complete live runs committed in `api/runs/golden/` with their docx and pptx, at least one containing a real REVISE round
- [ ] Playwright `web/tests/e2e-golden.spec.ts` against the real API (no Anthropic call): replay a golden run at 20x, assert fan-out, REVISE banner, artifacts, and that the docx download returns HTTP 200
- [ ] `docs/DEMO.md`: 2-minute script (start live run, switch to golden replay at 10x, Enforcer moment, open docx then pptx) and who says what
- [ ] Rehearsed once on the demo laptop with wifi off for the replay part


## Task 12: [A] Stretch: roster as swarm.yaml

### Goal
"Add your own specialist in 10 lines of YAML": the reuse story developers take home.

**Sequencing:** stretch, whoever is free after wave 3. Depends on: #7. Do not start before the must-haves are done.

### Definition of Done
- [ ] `swarm/swarm.yaml` defines every agent: id, name, model, system prompt, skills, colour, prop
- [ ] `bootstrap.py` builds the roster from it; adding an agent needs only a YAML block
- [ ] `GET /api/roster` exposes ids, names and colours; the web reads colours from it
- [ ] README section "Add your own specialist"
- [ ] Playwright board spec still passes


