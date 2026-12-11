import type { AgentId } from "@/events/source";

export const COLORS: Record<AgentId, string> = {
  coordinator: "#6ea8ff",
  pricing: "#ffb84d",
  legal: "#b48cff",
  technical_fit: "#4fd6a0",
  competitive: "#ff7d9c",
  enforcer: "#2b2f3a",
};

function Prop({ id }: { id: AgentId }) {
  switch (id) {
    case "pricing":
      return (
        <g transform="translate(112 118)">
          <rect width="40" height="50" rx="8" fill="#2a2f3d" />
          <rect x="6" y="6" width="28" height="12" rx="3" fill="#bff5d4" />
          {[0, 1, 2].map((r) =>
            [0, 1, 2].map((c) => <circle key={`${r}${c}`} cx={10 + c * 10} cy={27 + r * 9} r="3" fill="#ffb84d" />),
          )}
        </g>
      );
    case "legal":
      return (
        <g transform="translate(118 108) rotate(-25 20 20)">
          <rect x="4" y="0" width="34" height="16" rx="5" fill="#7a4b2a" />
          <rect x="19" y="14" width="6" height="44" rx="3" fill="#a06a3c" />
        </g>
      );
    case "technical_fit":
      return (
        <g transform="translate(116 112) rotate(30 20 30)">
          <rect x="17" y="14" width="8" height="46" rx="4" fill="#cfd6e4" />
          <path d="M8 0 h8 v14 h10 v-14 h8 v18 q0 8 -9 10 h-10 q-9 -2 -9 -10z" fill="#e6ebf5" />
        </g>
      );
    case "competitive":
      return (
        <g transform="translate(108 112)">
          <rect x="0" y="6" width="24" height="40" rx="10" fill="#2a2f3d" />
          <rect x="28" y="6" width="24" height="40" rx="10" fill="#2a2f3d" />
          <rect x="20" y="20" width="12" height="10" fill="#444b5e" />
          <circle cx="12" cy="46" r="9" fill="#8fd3ff" />
          <circle cx="40" cy="46" r="9" fill="#8fd3ff" />
        </g>
      );
    case "coordinator":
      return (
        <g>
          <path d="M52 78 q48 -64 96 0" fill="none" stroke="#1d2433" strokeWidth="7" strokeLinecap="round" />
          <rect x="42" y="76" width="16" height="26" rx="7" fill="#1d2433" />
          <rect x="142" y="76" width="16" height="26" rx="7" fill="#1d2433" />
          <path d="M148 100 q4 26 -28 34" fill="none" stroke="#1d2433" strokeWidth="4" strokeLinecap="round" />
          <circle cx="118" cy="134" r="6" fill="#ffd166" />
        </g>
      );
    case "enforcer":
      return (
        <g transform="translate(112 122)">
          <rect width="46" height="40" rx="8" fill="#14161d" stroke="#ff4d5e" strokeWidth="3" />
          <rect x="14" y="8" width="18" height="24" rx="9" fill="#3a3f4f" />
          <circle cx="23" cy="14" r="6" fill="#ff4d5e" />
        </g>
      );
  }
}

export function Character({ id }: { id: AgentId }) {
  const fill = COLORS[id];
  const dark = id === "enforcer";
  return (
    <svg viewBox="0 0 200 200" className="blob" aria-hidden="true">
      <ellipse cx="100" cy="188" rx="62" ry="9" fill="rgba(0,0,0,0.35)" />
      <g className="body">
        <path
          d="M100 24 C150 22 178 62 172 112 C168 156 140 180 100 180 C60 180 32 156 28 112 C22 62 50 26 100 24Z"
          fill={fill}
          stroke={dark ? "#ff4d5e" : "rgba(255,255,255,0.35)"}
          strokeWidth={dark ? 3 : 2}
        />
        <ellipse cx="72" cy="56" rx="22" ry="11" fill="rgba(255,255,255,0.22)" />
        <g className="eyes">
          <ellipse cx="76" cy="92" rx="14" ry="17" fill="#fff" />
          <ellipse cx="124" cy="92" rx="14" ry="17" fill="#fff" />
          <circle className="pupil" cx="79" cy="95" r="7" fill={dark ? "#ff4d5e" : "#1b2030"} />
          <circle className="pupil" cx="127" cy="95" r="7" fill={dark ? "#ff4d5e" : "#1b2030"} />
        </g>
        {dark ? (
          <path d="M82 128 q18 -8 36 0" fill="none" stroke="#ff4d5e" strokeWidth="4" strokeLinecap="round" />
        ) : (
          <path d="M82 122 q18 16 36 0" fill="none" stroke="#1b2030" strokeWidth="4" strokeLinecap="round" />
        )}
        <Prop id={id} />
      </g>
    </svg>
  );
}
