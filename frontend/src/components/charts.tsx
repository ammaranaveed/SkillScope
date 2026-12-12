import { useState } from "react";
import { fmtInt } from "../lib/format";
import { useReady } from "../lib/hooks";

export interface BarItem {
  label: string;
  value: number;
  display: string;
  color?: string;
}

/** Horizontal bars that grow in and animate again when the values change. */
export function BarList({ items, color = "var(--coral)" }: { items: BarItem[]; color?: string }) {
  const ready = useReady();
  const top = Math.max(...items.map((item) => item.value), 0.0001);
  return (
    <ul className="space-y-3.5">
      {items.map((item, index) => (
        <li key={item.label}>
          <div className="flex items-baseline justify-between gap-3 text-sm">
            <span className="font-medium">{item.label}</span>
            <span className="t-muted tabular-nums">{item.display}</span>
          </div>
          <div className="bar-track mt-1.5">
            <div
              className="bar-fill"
              style={{
                width: ready ? `${(item.value / top) * 100}%` : "0%",
                background: item.color ?? color,
                transitionDelay: `${index * 45}ms`,
              }}
            />
          </div>
        </li>
      ))}
    </ul>
  );
}

export interface Slice {
  label: string;
  value: number;
  color: string;
}

type Segment = Slice & { length: number; offset: number };

/** A donut chart with a legend. Hovering a legend row or a slice highlights it. */
export function Donut({ slices, centerValue, centerLabel }: { slices: Slice[]; centerValue: string; centerLabel: string }) {
  const ready = useReady();
  const [hover, setHover] = useState<string | null>(null);
  const total = slices.reduce((sum, slice) => sum + slice.value, 0) || 1;
  const radius = 42;
  const circumference = 2 * Math.PI * radius;

  const segments = slices.reduce<Segment[]>((list, slice) => {
    const last = list[list.length - 1];
    const offset = last ? last.offset + last.length : 0;
    list.push({ ...slice, length: (slice.value / total) * circumference, offset });
    return list;
  }, []);

  return (
    <div className="flex flex-col items-center gap-6 sm:flex-row sm:items-center">
      <div className="relative h-52 w-52 shrink-0">
        <svg viewBox="0 0 120 120" className="h-full w-full -rotate-90" role="img" aria-label="Role family split">
          <circle cx="60" cy="60" r={radius} fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="14" />
          {segments.map((segment) => (
            <circle
              key={segment.label}
              cx="60"
              cy="60"
              r={radius}
              fill="none"
              stroke={segment.color}
              strokeWidth={hover === segment.label ? 18 : 14}
              strokeDasharray={`${ready ? Math.max(segment.length - 2, 0) : 0} ${circumference}`}
              strokeDashoffset={-segment.offset}
              style={{ transition: "stroke-dasharray 1s var(--ease), stroke-width .25s ease" }}
              onMouseEnter={() => setHover(segment.label)}
              onMouseLeave={() => setHover(null)}
            />
          ))}
        </svg>
        <div className="pointer-events-none absolute inset-0 grid place-content-center text-center">
          <div className="font-display text-3xl font-bold tabular-nums">{centerValue}</div>
          <div className="t-muted text-xs">{centerLabel}</div>
        </div>
      </div>

      <ul className="w-full space-y-1.5">
        {segments.map((segment) => (
          <li
            key={segment.label}
            className="flex items-center justify-between gap-3 rounded-xl px-3 py-1.5 text-sm transition-colors"
            style={{ background: hover === segment.label ? "rgba(255,255,255,0.07)" : "transparent" }}
            onMouseEnter={() => setHover(segment.label)}
            onMouseLeave={() => setHover(null)}
          >
            <span className="flex items-center gap-2.5">
              <span className="h-3 w-3 rounded-full" style={{ background: segment.color }} />
              {segment.label}
            </span>
            <span className="t-muted tabular-nums">
              {fmtInt(segment.value)} · {((segment.value / total) * 100).toFixed(0)}%
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Vertical columns (for example postings per month). */
export function ColumnChart({ items, color = "var(--coral)", height = 160 }: { items: { label: string; value: number }[]; color?: string; height?: number }) {
  const ready = useReady();
  const max = Math.max(...items.map((item) => item.value), 1);
  return (
    <div>
      <div className="flex items-end gap-1.5 sm:gap-2" style={{ height }} role="img" aria-label="Postings per month">
        {items.map((item, index) => (
          <div key={item.label} className="flex h-full flex-1 items-end" title={`${item.label}: ${fmtInt(item.value)} postings`}>
            <div
              className="col w-full rounded-t-lg"
              style={{
                height: ready ? `${(item.value / max) * 100}%` : "0%",
                background: `linear-gradient(180deg, ${color}, color-mix(in srgb, ${color} 30%, transparent))`,
                transitionDelay: `${index * 40}ms`,
              }}
            />
          </div>
        ))}
      </div>
      <div className="t-dim mt-2 flex gap-1.5 text-[11px] sm:gap-2">
        {items.map((item) => (
          <span key={item.label} className="flex-1 text-center">
            {item.label}
          </span>
        ))}
      </div>
    </div>
  );
}