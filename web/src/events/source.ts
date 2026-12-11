export const AGENT_IDS = ["coordinator", "pricing", "legal", "technical_fit", "competitive", "enforcer"] as const;
export type AgentId = (typeof AGENT_IDS)[number];
export type Status = "idle" | "thinking" | "working" | "waiting" | "done" | "rejected";

export interface RunEvent {
  v: number;
  run_id: string;
  seq: number;
  ts: string;
  type: string;
  agent?: AgentId;
  status?: string;
  from?: AgentId;
  to?: AgentId;
  summary?: string;
  delta?: string;
  tool?: string;
  round?: number;
  verdict?: "SHIP_IT" | "REVISE" | "STOP";
  culprits?: AgentId[];
  reasons?: string[];
  kind?: "docx" | "pptx";
  name?: string;
  url?: string;
  rfp_name?: string;
  mode?: string;
  error?: string;
}

export interface SourceOptions {
  run: string | null;
  speed: number;
  live?: boolean;
}

export function startSource(opts: SourceOptions, onEvent: (e: RunEvent) => void): () => void {
  if (opts.run) {
    const qs = opts.live ? "" : `?replay=1&speed=${opts.speed}`;
    const es = new EventSource(`/api/runs/${encodeURIComponent(opts.run)}/events${qs}`);
    es.onmessage = (m) => onEvent(JSON.parse(m.data));
    return () => es.close();
  }
  let stopped = false;
  let timer: ReturnType<typeof setTimeout> | undefined;
  fetch("/fixtures/sample-run.jsonl")
    .then((r) => r.text())
    .then((text) => {
      const events: RunEvent[] = text
        .split("\n")
        .filter((l) => l.trim())
        .map((l) => JSON.parse(l));
      let i = 0;
      const step = () => {
        if (stopped || i >= events.length) {
          return;
        }
        const ev = events[i++];
        onEvent(ev);
        const next = events[i];
        if (next) {
          const gap = Math.min(Date.parse(next.ts) - Date.parse(ev.ts), 4000);
          timer = setTimeout(step, Math.max(gap, 0) / opts.speed);
        }
      };
      step();
    });
  return () => {
    stopped = true;
    if (timer) {
      clearTimeout(timer);
    }
  };
}
