export function Logo() {
  return (
    <span className="brand">
      <svg width="36" height="36" viewBox="0 0 40 40" fill="none" aria-hidden>
        <rect width="40" height="40" rx="12" fill="#08796e" />
        <path d="M6 18 33 7 23 34l-5-11L33 7 14 21z" fill="white" />
        <path d="m14 21 1 9 3-7L33 7" fill="#6ae0cd" />
      </svg>
      DeskPilot <em>AI</em>
    </span>
  );
}
export function Landscape() {
  return (
    <svg className="landscape" viewBox="0 0 600 265" fill="none" aria-hidden>
      <defs>
        <linearGradient id="ridge" x2=".3" y2="1">
          <stop stopColor="#56bda9" />
          <stop offset="1" stopColor="#157f79" />
        </linearGradient>
        <linearGradient id="wing" x1="0" y1="1" x2="1" y2="0">
          <stop stopColor="#139789" />
          <stop offset="1" stopColor="#61d8ba" />
        </linearGradient>
        <linearGradient id="fade">
          <stop stopColor="white" stopOpacity="0" />
          <stop offset=".46" stopColor="white" />
        </linearGradient>
        <mask id="hills">
          <rect width="600" height="265" fill="url(#fade)" />
        </mask>
      </defs>
      <g mask="url(#hills)">
        <circle cx="466" cy="140" r="98" fill="#fff9dc" opacity=".87" />
        <path
          d="M140 210 265 118l74 52 47-35 84 45 73-83 88 63v120H0"
          fill="#abdfd0"
        />
        <path
          d="m110 247 116-73 83 25 115-64 81 34 112-63v165H0"
          fill="#7dcebd"
        />
        <path
          d="m182 268 113-53 50-7 91-54 69 45 110-40v116"
          fill="url(#ridge)"
        />
        <path d="m285 275 134-55 42-4 79-38 80-14v106" fill="#12867b" />
        <path d="m418 269 89-35 50-11 70-34v80" fill="#09665f" />
        <g fill="white" opacity=".85">
          <path d="M93 108q4-14 20-12c10-28 46-27 53 0q18-2 22 12zM481 85q4-14 22-11c7-28 46-30 51 0q21-2 25 11zM312 169q5-9 15-8c4-15 25-15 31 0q13-1 15 8z" />
        </g>
      </g>
      <path
        d="M26 224C155 235 291 148 245 133c-47-16-68 86 73 2"
        stroke="#208e81"
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeDasharray="6 9"
      />
      <g transform="translate(283 15) rotate(4 100 64)">
        <path d="M0 75 193 1 62 96z" fill="url(#wing)" />
        <path d="M62 96 193 1 78 140z" fill="#085752" />
        <path d="m78 140 14-38L193 1" fill="#0b7168" />
        <path d="M86 102 193 1l-42 135z" fill="url(#wing)" />
        <path d="M0 75 193 1 58 85z" fill="#f4fffe" />
        <path d="m86 102 107-101-88 111z" fill="#94ecce" />
      </g>
    </svg>
  );
}
