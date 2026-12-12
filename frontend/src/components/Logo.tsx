/** The SkillScope logo: a magnifying glass with a rising trend line inside. */
export function Logo({ size = 40, wordmark = false }: { size?: number; wordmark?: boolean }) {
  return (
    <span className="inline-flex items-center gap-3">
      <span
        className="logo-mark group-hover:-rotate-12 group-hover:scale-110"
        style={{
          width: size,
          height: size,
          borderRadius: size * 0.28,
          transition: "rotate .35s var(--ease), scale .35s var(--ease)",
        }}
        aria-hidden="true"
      >
        <svg viewBox="0 0 32 32" width={size} height={size} fill="none" stroke="#fff" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="14" cy="14" r="7" strokeWidth="2.6" />
          <path d="M19.4 19.4L25 25" strokeWidth="3" />
          <path d="M10.6 16.6l2.6-3 2.2 1.6 2.6-3.6" strokeWidth="2" />
        </svg>
      </span>
      {wordmark && (
        <span className="font-display text-xl font-bold tracking-tight">
          Skill<span className="gradient-text">Scope</span>
        </span>
      )}
    </span>
  );
}