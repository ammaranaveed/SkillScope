import { Fragment, useState } from "react";
import type { MouseEvent } from "react";
import { fmtInt } from "../lib/format";
import { useReady } from "../lib/hooks";

export interface BarItem {
  label: string;
  value: number;
  display: string;
  color?: string;
}

/** Horizontal bars that grow in and animate again when the values change. */
export function BarList({ items, color = "var(--coral)", max }: { items: BarItem[]; color?: string; max?: number }) {
  const ready = useReady();
  const top = max ?? Math.max(...items.map((item) => item.value), 0.0001);
  return (
    <ul className="space-y-3.5">
      {items.map((item, index) => (
        <li key={item.label}>
          <div className="flex items-baseline justify-between gap-3 text-sm">
            <span className="font-medium">{item.label}</span>
            <span className="t-muted whitespace-nowrap tabular-nums">{item.display}</span>
          </div>
          <div className="bar-track mt-1.5">
            <div
              className="bar-fill"
              style={{
                width: ready ? `${Math.min(100, (item.value / top) * 100)}%` : "0%",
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

/** A donut chart with its legend underneath. Hovering a slice or a legend row highlights it. */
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
    <div className="flex flex-col items-center gap-6">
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

      <ul className="w-full space-y-1">
        {segments.map((segment) => (
          <li
            key={segment.label}
            className="flex items-center justify-between gap-3 rounded-xl px-3 py-1.5 text-sm transition-colors"
            style={{ background: hover === segment.label ? "rgba(255,255,255,0.07)" : "transparent" }}
            onMouseEnter={() => setHover(segment.label)}
            onMouseLeave={() => setHover(null)}
          >
            <span className="flex min-w-0 items-center gap-2.5">
              <span className="h-3 w-3 shrink-0 rounded-full" style={{ background: segment.color }} />
              <span className="truncate">{segment.label}</span>
            </span>
            <span className="t-muted whitespace-nowrap tabular-nums">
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

export interface LineSeries {
  name: string;
  color: string;
  points: { label: string; value: number }[];
}

const pctText = (value: number) => `${(value * 100).toFixed(0)}%`;

/** Multi-line chart with a hover read-out. All series share the same x labels. */
export function LineChart({ series, format = pctText }: { series: LineSeries[]; format?: (value: number) => string }) {
  const [hover, setHover] = useState<number | null>(null);
  const labels = series[0]?.points.map((point) => point.label) ?? [];
  const n = labels.length;
  if (!n) return <p className="t-muted">Pick at least one skill to draw a line.</p>;

  const W = 640;
  const H = 270;
  const left = 48;
  const right = 16;
  const top = 14;
  const bottom = 30;
  const maxValue = Math.max(...series.flatMap((s) => s.points.map((p) => p.value)), 0.0001) * 1.12;
  const x = (i: number) => left + (n === 1 ? 0 : (i / (n - 1)) * (W - left - right));
  const y = (v: number) => top + (1 - v / maxValue) * (H - top - bottom);
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((t) => t * maxValue);

  const onMove = (event: MouseEvent<SVGSVGElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    const px = ((event.clientX - box.left) / box.width) * W;
    const index = Math.round(((px - left) / (W - left - right)) * (n - 1));
    setHover(Math.max(0, Math.min(n - 1, index)));
  };

  return (
    <div className="relative">
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label="Monthly share of postings" onMouseMove={onMove} onMouseLeave={() => setHover(null)}>
        {ticks.map((tick) => (
          <g key={tick}>
            <line x1={left} x2={W - right} y1={y(tick)} y2={y(tick)} stroke="rgba(255,255,255,0.08)" />
            <text x={left - 8} y={y(tick) + 4} textAnchor="end" fontSize="11" fill="#8a8095">
              {format(tick)}
            </text>
          </g>
        ))}
        {labels.map((label, i) => (
          <text key={label} x={x(i)} y={H - 8} textAnchor="middle" fontSize="11" fill="#8a8095">
            {label}
          </text>
        ))}
        {hover !== null && <line x1={x(hover)} x2={x(hover)} y1={top} y2={H - bottom} stroke="rgba(255,255,255,0.25)" strokeDasharray="4 4" />}
        {series.map((s) => (
          <g key={s.name}>
            <path
              className="draw"
              pathLength={1}
              d={s.points.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(p.value).toFixed(1)}`).join(" ")}
              fill="none"
              stroke={s.color}
              strokeWidth="3"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            {hover !== null && s.points[hover] && <circle cx={x(hover)} cy={y(s.points[hover].value)} r="5" fill={s.color} stroke="#0d0a13" strokeWidth="2" />}
          </g>
        ))}
      </svg>
      {hover !== null && (
        <div
          className="pointer-events-none absolute top-2 rounded-xl border border-white/15 bg-[#1b1426]/95 px-3 py-2 text-xs shadow-xl"
          style={{ left: `${(x(hover) / W) * 100}%`, transform: x(hover) > W * 0.6 ? "translateX(-105%)" : "translateX(8px)" }}
        >
          <div className="mb-1 font-semibold">{labels[hover]}</div>
          {series.map((s) => (
            <div key={s.name} className="flex items-center gap-2">
              <span className="h-2 w-2 rounded-full" style={{ background: s.color }} />
              {s.name}: {s.points[hover] ? format(s.points[hover].value) : "-"}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

/** A grid of coloured cells: rows x columns, brighter = bigger value (0 to 1). */
export function Heatmap({
  rows,
  cols,
  values,
  rowColor,
}: {
  rows: string[];
  cols: string[];
  values: Record<string, Record<string, number>>;
  rowColor: (row: string) => string;
}) {
  const max = Math.max(...rows.flatMap((r) => cols.map((c) => values[r]?.[c] ?? 0)), 0.0001);
  return (
    <div className="overflow-x-auto pb-2">
      <div className="grid min-w-[640px] gap-1.5" style={{ gridTemplateColumns: `160px repeat(${cols.length}, minmax(44px, 1fr))` }}>
        <div />
        {cols.map((col) => (
          <div key={col} className="t-muted truncate px-1 text-center text-xs font-medium" title={col}>
            {col}
          </div>
        ))}
        {rows.map((row) => (
          <Fragment key={row}>
            <div className="flex items-center text-sm font-medium">
              <span className="mr-2 h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: rowColor(row) }} />
              <span className="truncate">{row}</span>
            </div>
            {cols.map((col) => {
              const value = values[row]?.[col] ?? 0;
              return (
                <div
                  key={col}
                  className="hm-cell"
                  title={`${row} · ${col}: ${(value * 100).toFixed(0)}% of postings`}
                  style={{ background: `color-mix(in srgb, ${rowColor(row)} ${Math.round(6 + (80 * value) / max)}%, transparent)` }}
                >
                  {Math.round(value * 100)}
                </div>
              );
            })}
          </Fragment>
        ))}
      </div>
    </div>
  );
}

/** A score (0 to 1) as a dot, with a soft bar showing its 95% interval. */
export function IntervalBar({ value, low, high, color }: { value: number; low: number; high: number; color: string }) {
  const ready = useReady();
  const pct = (v: number) => `${Math.max(0, Math.min(1, v)) * 100}%`;
  return (
    <div
      className="relative h-3 rounded-full bg-white/[0.07]"
      role="img"
      aria-label={`${value.toFixed(3)}, 95% interval ${low.toFixed(3)} to ${high.toFixed(3)}`}
    >
      <div
        className="absolute top-0 h-full rounded-full opacity-40 transition-all duration-1000"
        style={{ left: pct(low), width: ready ? `calc(${pct(high)} - ${pct(low)})` : "0%", background: color }}
      />
      <div
        className="absolute top-1/2 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-[#0d0a13] transition-all duration-1000"
        style={{ left: ready ? pct(value) : pct(low), background: color }}
      />
    </div>
  );
}