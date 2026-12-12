import type { CSSProperties, MouseEvent, ReactNode } from "react";
import { RefreshCw } from "lucide-react";
import { fmtInt } from "../lib/format";
import { useCountUp } from "../lib/hooks";

/** Inline style that sets CSS variables, e.g. vars({ "--c": "red" }). */
export function vars(values: Record<string, string | number>): CSSProperties {
  return values as unknown as CSSProperties;
}

export function Card({
  children,
  className = "",
  spotlight = true,
  lift = false,
  style,
}: {
  children: ReactNode;
  className?: string;
  spotlight?: boolean;
  lift?: boolean;
  style?: CSSProperties;
}) {
  // The glow follows the mouse: the pointer position is stored in two CSS variables.
  const onMove = (event: MouseEvent<HTMLDivElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    event.currentTarget.style.setProperty("--mx", `${event.clientX - box.left}px`);
    event.currentTarget.style.setProperty("--my", `${event.clientY - box.top}px`);
  };
  return (
    <div
      className={`card ${spotlight ? "card-spot" : ""} ${lift ? "card-lift" : ""} ${className}`}
      onMouseMove={spotlight ? onMove : undefined}
      style={style}
    >
      {children}
    </div>
  );
}

export function Chip({
  children,
  color = "var(--muted)",
  onClick,
  active = false,
  title,
}: {
  children: ReactNode;
  color?: string;
  onClick?: () => void;
  active?: boolean;
  title?: string;
}) {
  const className = `chip ${onClick ? "chip-btn" : ""} ${active ? "chip-active" : ""}`;
  if (onClick) {
    return (
      <button type="button" className={className} style={vars({ "--c": color })} onClick={onClick} aria-pressed={active} title={title}>
        {children}
      </button>
    );
  }
  return (
    <span className={className} style={vars({ "--c": color })} title={title}>
      {children}
    </span>
  );
}

export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`skeleton ${className}`} aria-hidden="true" />;
}

export function Spinner() {
  return <span className="spinner" aria-hidden="true" />;
}

export function PageHeader({
  eyebrow,
  title,
  subtitle,
  color = "var(--coral)",
}: {
  eyebrow: string;
  title: ReactNode;
  subtitle?: string;
  color?: string;
}) {
  return (
    <header className="mb-8">
      <p className="text-sm font-semibold uppercase tracking-widest" style={{ color }}>
        {eyebrow}
      </p>
      <h1 className="font-display mt-2 text-3xl font-bold sm:text-4xl lg:text-5xl">{title}</h1>
      {subtitle && <p className="t-muted mt-3 max-w-2xl text-lg">{subtitle}</p>}
    </header>
  );
}

export function StatCard({
  label,
  value,
  suffix = "",
  hint,
  color,
  icon,
  index = 0,
}: {
  label: string;
  value: number;
  suffix?: string;
  hint?: string;
  color: string;
  icon: ReactNode;
  index?: number;
}) {
  const animated = useCountUp(value);
  return (
    <Card lift className="rise p-5" style={vars({ "--i": index })}>
      <div className="flex items-start justify-between gap-3">
        <p className="t-muted text-sm font-medium">{label}</p>
        <span
          className="grid h-10 w-10 place-items-center rounded-xl"
          style={{ background: `color-mix(in srgb, ${color} 16%, transparent)`, color }}
        >
          {icon}
        </span>
      </div>
      <p className="font-display mt-3 text-4xl font-bold tabular-nums">
        {fmtInt(animated)}
        <span className="text-2xl" style={{ color }}>
          {suffix}
        </span>
      </p>
      {hint && <p className="t-dim mt-1 text-sm">{hint}</p>}
    </Card>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <Card className="rise mx-auto max-w-xl p-8 text-center" spotlight={false}>
      <div className="mx-auto grid h-14 w-14 place-items-center rounded-2xl text-2xl font-bold" style={{ background: "rgba(255,107,87,.15)", color: "var(--coral)" }}>
        !
      </div>
      <h2 className="font-display mt-4 text-xl font-semibold">Something is not right</h2>
      <p className="t-muted mt-2">{message}</p>
      <p className="t-dim mt-2 text-sm">
        Backend not running? Start it with <code className="rounded bg-white/10 px-1.5 py-0.5">uvicorn backend.main:app --reload --port 8000</code>
      </p>
      {onRetry && (
        <button type="button" className="btn btn-ghost mt-5" onClick={onRetry}>
          <RefreshCw size={16} /> Try again
        </button>
      )}
    </Card>
  );
}

export function EmptyState({ title, text, action }: { title: string; text: string; action?: ReactNode }) {
  return (
    <Card className="rise p-10 text-center" spotlight={false}>
      <p className="font-display text-xl font-semibold">{title}</p>
      <p className="t-muted mx-auto mt-2 max-w-md">{text}</p>
      {action && <div className="mt-5">{action}</div>}
    </Card>
  );
}