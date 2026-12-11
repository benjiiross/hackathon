# Event contract v1

The only interface between `api/` (producer) and `web/` (consumer). Announce any change to the whole team before pushing it. Check a recording with `python contract/validate.py <file.jsonl>`.

## Envelope

One JSON object per line in a `.jsonl` recording, and one object per SSE `data:` frame.

```json
{"v":1,"run_id":"sample","seq":1,"ts":"2026-05-18T09:41:07.412Z","type":"run.started","rfp_name":"Acme Corp Enterprise Data Platform","mode":"replay"}
```

| Field | Type | Rule |
|---|---|---|
| `v` | int | Always `1`. |
| `run_id` | string | Non-empty, identical on every event of a run. |
| `seq` | int | Starts at `1`, increases by exactly `1` per event within a run. |
| `ts` | string | ISO-8601 UTC with milliseconds and a `Z` suffix, for example `2026-05-18T09:41:07.412Z`. Never decreases within a run. |
| `type` | string | One of the event types below. |

Payload fields sit at the top level next to the envelope fields. Keys not listed for a type are rejected by the validator.

## Agent IDs (fixed)

`coordinator`, `pricing`, `legal`, `technical_fit`, `competitive`, `enforcer`

Every `agent`, `from`, `to` and `culprits` entry is one of these.

## Event types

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

### Field rules

- `rfp_name`, `name`, `url`, `tool`: non-empty strings.
- `summary`: 1 to 140 characters. A one-line description of the message, not its full body.
- `delta`: a non-empty chunk of streamed text. The consumer concatenates the deltas of one agent in `seq` order to rebuild its message.
- `round`: integer, at least `1`. The enforcer review round, counted per run.
- `culprits`: the agents whose work the enforcer sends back. Empty for `SHIP_IT`.
- `reasons`: one string per finding, each non-empty.
- `duration_ms`: integer, at least `0`, run wall-clock time.
- `error`: string. Present only when `status` is `error`.

### Semantics

- `agent.spawned` is the first event that mentions an agent.
- A delegation or reply is a `message.sent` (at the sender, when it leaves) followed by a `message.received` (at the recipient, when it lands). Both carry the same `from`, `to` and `summary`.
- `agent.status: rejected` marks an agent whose work the enforcer sent back. A later `working` starts the revision.
- `tool.used.tool` is a tool or skill name, for example `read_file` or `skill:docx`.
- `artifact.ready.url` is the path served by `GET /api/runs/{run_id}/artifacts/{name}`.
- `run.started` is the first event and `run.finished` the last.

## HTTP

- `POST /api/runs` (optional multipart `rfp`) -> `{run_id}`
- `GET /api/runs` -> recorded runs
- `GET /api/runs/{run_id}/events` -> SSE, full history first then live; `?replay=1&speed=N` replays a recording
- `GET /api/runs/{run_id}/artifacts/{name}` -> file
- `GET /api/health` -> `{"status":"ok"}`

## Fixture

`contract/fixtures/sample-run.jsonl` is a complete, valid run (`run_id` `sample`, `mode` `replay`): four specialists spawned, replies, a draft to the enforcer, `REVISE` on round 1 against `pricing`, re-delegation, `SHIP_IT` on round 2, both artifacts, `run.finished` ok. The web mock mode and the API replay tests read it.
