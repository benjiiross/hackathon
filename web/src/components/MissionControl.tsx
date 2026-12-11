import { useCallback, useEffect, useRef, useState } from "react";
import { Character } from "@/components/Character";
import { AGENT_IDS, startSource, type AgentId, type RunEvent, type Status } from "@/events/source";

const POS: Record<AgentId, [number, number]> = {
  coordinator: [50, 40],
  pricing: [17, 17],
  legal: [83, 17],
  technical_fit: [17, 63],
  competitive: [83, 63],
  enforcer: [50, 83],
};
const LABEL: Record<AgentId, string> = {
  coordinator: "Coordinator",
  pricing: "Elena · Pricing",
  legal: "Mathieu · Legal",
  technical_fit: "Eden · Technical fit",
  competitive: "Pierre · Competitive",
  enforcer: "Romain · Père Fouettard",
};
const FAKE_NOTE = "Houss is a fictional vendor. Don't drop confidential documents.";

interface Token {
  id: number;
  from: AgentId;
  to: AgentId;
  summary: string;
}
interface Artifact {
  kind: "docx" | "pptx";
  name: string;
  url: string;
}
interface Verdict {
  round: number;
  verdict: "SHIP_IT" | "REVISE" | "STOP";
  culprits: AgentId[];
  reasons: string[];
}
interface RunSummary {
  run_id: string;
  rfp_name?: string;
}

type Statuses = Record<AgentId, Status>;
const initialStatuses = (): Statuses => ({
  coordinator: "idle",
  pricing: "idle",
  legal: "idle",
  technical_fit: "idle",
  competitive: "idle",
  enforcer: "idle",
});

function describe(e: RunEvent): string {
  switch (e.type) {
    case "run.started":
      return `run started: ${e.rfp_name}`;
    case "agent.spawned":
      return `${e.agent} spawned`;
    case "agent.status":
      return `${e.agent} is ${e.status}`;
    case "message.sent":
      return `${e.from} -> ${e.to}: ${e.summary}`;
    case "message.received":
      return `${e.to} received from ${e.from}`;
    case "agent.text":
      return `${e.agent}: ${e.delta}`;
    case "tool.used":
      return `${e.agent} used ${e.tool}`;
    case "enforcer.verdict":
      return `verdict ${e.verdict} (round ${e.round})`;
    case "artifact.ready":
      return `artifact ready: ${e.name}`;
    case "run.finished":
      return `run finished: ${e.status}`;
    default:
      return e.type;
  }
}

export function MissionControl({ initialRun, initialSpeed }: { initialRun: string | null; initialSpeed: number }) {
  const [run, setRun] = useState<string | null>(initialRun);
  const [live, setLive] = useState(false);
  const [speed, setSpeed] = useState(initialSpeed);
  const [session, setSession] = useState(0);
  const [statuses, setStatuses] = useState<Statuses>(initialStatuses);
  const [events, setEvents] = useState<RunEvent[]>([]);
  const [tokens, setTokens] = useState<Token[]>([]);
  const [artifacts, setArtifacts] = useState<Artifact[]>([]);
  const [verdicts, setVerdicts] = useState<Verdict[]>([]);
  const [pulled, setPulled] = useState<AgentId[]>([]);
  const [runStatus, setRunStatus] = useState("running");
  const [rfpName, setRfpName] = useState("");
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [message, setMessage] = useState("");
  const [eggClicks, setEggClicks] = useState(0);
  const [egg, setEgg] = useState(false);
  const tokenId = useRef(0);
  const timelineRef = useRef<HTMLOListElement>(null);

  const reset = () => {
    setStatuses(initialStatuses());
    setEvents([]);
    setTokens([]);
    setArtifacts([]);
    setVerdicts([]);
    setPulled([]);
    setRunStatus("running");
    setRfpName("");
  };

  const onEvent = useCallback((e: RunEvent) => {
    setEvents((prev) => [...prev, e]);
    switch (e.type) {
      case "run.started":
        setRfpName(e.rfp_name ?? "");
        break;
      case "agent.status":
        if (e.agent && e.status) {
          const agent = e.agent;
          const status = e.status as Status;
          setStatuses((s) => ({ ...s, [agent]: status }));
        }
        break;
      case "message.sent":
        if (e.from && e.to) {
          const id = ++tokenId.current;
          const tok: Token = { id, from: e.from, to: e.to, summary: e.summary ?? "" };
          setTokens((t) => [...t, tok]);
          setTimeout(() => setTokens((t) => t.filter((x) => x.id !== id)), 1600);
        }
        break;
      case "enforcer.verdict":
        if (e.verdict && e.round !== undefined) {
          const v: Verdict = { round: e.round, verdict: e.verdict, culprits: e.culprits ?? [], reasons: e.reasons ?? [] };
          setVerdicts((vs) => [...vs, v]);
          if (e.verdict === "REVISE") {
            setPulled(v.culprits);
            setTimeout(() => setPulled([]), 2200);
          }
        }
        break;
      case "artifact.ready":
        if (e.kind && e.name && e.url) {
          const a: Artifact = { kind: e.kind, name: e.name, url: e.url };
          setArtifacts((as) => [...as, a]);
        }
        break;
      case "run.finished":
        setRunStatus(e.status === "ok" ? "finished" : "error");
        break;
    }
  }, []);

  useEffect(() => {
    reset();
    return startSource({ run, speed, live }, onEvent);
  }, [run, speed, live, session, onEvent]);

  useEffect(() => {
    const el = timelineRef.current;
    if (el) {
      el.scrollTop = el.scrollHeight;
    }
  }, [events.length]);

  useEffect(() => {
    fetch("/api/runs")
      .then((r) => (r.ok ? r.json() : []))
      .then((data) => {
        const list: unknown = Array.isArray(data) ? data : data?.runs;
        if (Array.isArray(list)) {
          setRuns(list.map((x) => (typeof x === "string" ? { run_id: x } : x)));
        }
      })
      .catch(() => undefined);
  }, []);

  const startLive = async () => {
    setMessage("");
    try {
      const r = await fetch("/api/runs", { method: "POST" });
      const body = await r.json();
      setLive(true);
      setRun(body.run_id);
      setSession((s) => s + 1);
    } catch {
      setMessage("Could not start a live run. Is the API on :8000?");
    }
  };

  const onDrop = async (file: File | undefined) => {
    if (!file) {
      return;
    }
    if (!/\.(md|txt)$/i.test(file.name)) {
      setMessage("Only .md or .txt files are accepted.");
      return;
    }
    setMessage("");
    const fd = new FormData();
    fd.append("rfp", file);
    try {
      const r = await fetch("/api/runs", { method: "POST", body: fd });
      const body = await r.json();
      setLive(true);
      setRun(body.run_id);
      setSession((s) => s + 1);
    } catch {
      setMessage("Upload failed. Is the API on :8000?");
    }
  };

  const lastVerdict = verdicts[verdicts.length - 1];
  const revise = [...verdicts].reverse().find((v) => v.verdict === "REVISE");
  const boardState = lastVerdict?.verdict === "STOP" ? "stopped" : lastVerdict?.verdict === "SHIP_IT" ? "shipped" : "";

  return (
    <div className="app" data-testid="board-root">
      <header className="topbar">
        <h1>
          Houss Deal Desk <span>mission control</span>
        </h1>
        <div className="rfp" data-testid="rfp-name">{rfpName}</div>
        <div className="speeds" data-testid="speed-picker">
          {[1, 5, 10, 20].map((s) => (
            <button key={s} data-testid={`speed-${s}`} className={s === speed ? "on" : ""} onClick={() => setSpeed(s)}>
              {s}x
            </button>
          ))}
        </div>
        <select
          data-testid="runs-picker"
          value={run ?? ""}
          onChange={(e) => {
            setLive(false);
            setRun(e.target.value || null);
          }}
        >
          <option value="">Sample run (mock)</option>
          {runs.map((r) => (
            <option key={r.run_id} value={r.run_id}>
              {r.rfp_name ?? r.run_id}
            </option>
          ))}
        </select>
        <button className="live" data-testid="start-live" onClick={startLive}>
          Start live run
        </button>
        <div
          className="drop"
          data-testid="dropzone"
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            onDrop(e.dataTransfer.files[0]);
          }}
        >
          <label>
            Drop an RFP (.md/.txt)
            <input data-testid="dropzone-input" type="file" hidden onChange={(e) => onDrop(e.target.files?.[0])} />
          </label>
          <small>{FAKE_NOTE}</small>
        </div>
        <div className={`status ${runStatus}`} data-testid="run-status" data-speed={speed}>
          {runStatus}
        </div>
      </header>
      {message && (
        <div className="message" data-testid="drop-message">
          {message}
        </div>
      )}
      <main className="main">
        <section className={`board ${boardState}`} data-testid="board">
          <div className="enforcer-zone" />
          <svg className="lines" viewBox="0 0 100 100" preserveAspectRatio="none">
            {AGENT_IDS.filter((a) => a !== "coordinator").map((a) => (
              <line key={a} x1={POS.coordinator[0]} y1={POS.coordinator[1]} x2={POS[a][0]} y2={POS[a][1]} />
            ))}
          </svg>
          {revise && (
            <div className="banner" data-testid="revise-banner">
              <strong>Sent back to work</strong>
              <span data-testid="revise-round">Round {revise.round}</span>
              <span data-testid="revise-culprits">{revise.culprits.join(", ")}</span>
              <ul>
                {revise.reasons.map((r) => (
                  <li key={r}>{r}</li>
                ))}
              </ul>
            </div>
          )}
          {lastVerdict?.verdict === "SHIP_IT" && (
            <div className="ship" data-testid="ship-it">
              SHIP IT
            </div>
          )}
          {lastVerdict?.verdict === "STOP" && (
            <div className="stop" data-testid="stop-banner">
              STOP: {lastVerdict.reasons.join(" / ")}
            </div>
          )}
          {AGENT_IDS.map((id) => {
            const isPulled = pulled.includes(id);
            const [x, y] = POS[id];
            const [ex, ey] = POS.enforcer;
            const px = isPulled ? x + (ex - x) * 0.6 : x;
            const py = isPulled ? y + (ey - y) * 0.6 : y;
            return (
              <div
                key={id}
                className={`agent s-${statuses[id]} ${isPulled ? "pulled" : ""}`}
                style={{ left: `${px}%`, top: `${py}%` }}
                data-testid={`agent-${id}`}
                data-status={statuses[id]}
                onClick={
                  id === "enforcer"
                    ? () => {
                        const n = eggClicks + 1;
                        setEggClicks(n);
                        if (n >= 3) {
                          setEgg(true);
                        }
                      }
                    : undefined
                }
              >
                <div className="bubble">
                  <i />
                  <i />
                  <i />
                </div>
                <Character id={id} />
                <span className="badge-done">&#10003;</span>
                <div className="name">{LABEL[id]}</div>
                {id === "enforcer" && egg && (
                  <div className="egg" data-testid="easter-egg">
                    Romain, a.k.a. Père Fouettard. He always knows who was naughty.
                  </div>
                )}
              </div>
            );
          })}
          {tokens.map((t) => (
            <div
              key={t.id}
              className="token"
              data-testid="token"
              title={t.summary}
              style={{
                ["--fx" as string]: `${POS[t.from][0]}%`,
                ["--fy" as string]: `${POS[t.from][1]}%`,
                ["--tx" as string]: `${POS[t.to][0]}%`,
                ["--ty" as string]: `${POS[t.to][1]}%`,
                animationDuration: `${Math.max(0.5, 1.4 / Math.sqrt(speed))}s`,
              }}
            >
              <span>{t.summary}</span>
            </div>
          ))}
          {artifacts.length > 0 && (
            <div className="artifacts">
              {artifacts.map((a) => (
                <a key={a.name} className="card" href={a.url} download data-testid={`artifact-${a.kind}`}>
                  <b>{a.kind.toUpperCase()}</b>
                  <span>{a.name}</span>
                  <em>Download</em>
                </a>
              ))}
            </div>
          )}
        </section>
        <aside className="timeline">
          <h2>Timeline</h2>
          <ol ref={timelineRef} data-testid="timeline">
            {events.map((e) => (
              <li key={e.seq} data-testid="timeline-line" className={e.type.replace(".", "-")}>
                <time>{e.ts.slice(11, 19)}</time> {describe(e)}
              </li>
            ))}
          </ol>
        </aside>
      </main>
    </div>
  );
}
