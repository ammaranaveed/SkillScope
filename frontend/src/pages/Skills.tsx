import { useState } from "react";
import { Info } from "lucide-react";
import { api } from "../api";
import { BarList, Heatmap, LineChart } from "../components/charts";
import { HowTo } from "../components/Help";
import { Card, Chip, EmptyState, ErrorState, PageHeader, Skeleton, vars } from "../components/ui";
import { colorFor, SKILL_PALETTE } from "../lib/families";
import { fmtInt, fmtPct, monthShort } from "../lib/format";
import { useApi, useReady } from "../lib/hooks";
import type { SkillShift } from "../types";

function Landscape() {
  const skills = useApi(api.skills, []);
  const trends = useApi(api.trends, []);
  const [chosen, setChosen] = useState<string[] | null>(null);

  if (skills.error && !skills.data) return <ErrorState message={skills.error} onRetry={skills.reload} />;
  if (!skills.data) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-96" />
        <Skeleton className="h-80" />
      </div>
    );
  }

  const history = skills.data.historical;
  const period = history.period ? `${history.period.start} to ${history.period.end}` : "2023";
  const monthly = trends.data?.monthly_skill_share ?? {};
  const trendSkills = Object.keys(monthly);
  const shown = chosen ?? trendSkills;
  const toggle = (skill: string) =>
    setChosen((previous) => {
      const current = previous ?? trendSkills;
      return current.includes(skill) ? current.filter((item) => item !== skill) : [...current, skill];
    });
  const series = trendSkills
    .filter((skill) => shown.includes(skill))
    .map((skill) => ({
      name: skill,
      color: SKILL_PALETTE[trendSkills.indexOf(skill) % SKILL_PALETTE.length],
      points: monthly[skill].map((point) => ({ label: monthShort(point.month), value: point.share })),
    }));

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="rise p-6" style={vars({ "--i": 1 })}>
          <h2 className="font-display text-xl font-semibold">Most asked-for skills in 2023</h2>
          <p className="t-muted mb-5 mt-1 text-sm">Share of postings (with at least one skill) that list each skill. {period}.</p>
          <BarList
            items={history.top_skills.slice(0, 15).map((item, index) => ({
              label: item.skill,
              value: item.share,
              display: `${fmtPct(item.share)} · ${fmtInt(item.count)}`,
              color: SKILL_PALETTE[index % SKILL_PALETTE.length],
            }))}
          />
        </Card>

        <Card className="rise p-6" style={vars({ "--i": 2 })}>
          <h2 className="font-display text-xl font-semibold">Skills that travel together</h2>
          <p className="t-muted mb-5 mt-1 text-sm">How often two skills appear in the same posting.</p>
          <BarList
            items={history.top_pairs.slice(0, 10).map((item, index) => ({
              label: `${item.pair[0]} + ${item.pair[1]}`,
              value: item.share,
              display: fmtPct(item.share),
              color: SKILL_PALETTE[(index + 2) % SKILL_PALETTE.length],
            }))}
          />
        </Card>
      </div>

      <Card className="rise p-6" spotlight={false} style={vars({ "--i": 3 })}>
        <h2 className="font-display text-xl font-semibold">Which skills belong to which role</h2>
        <p className="t-muted mb-5 mt-1 text-sm">
          Each cell is the percentage of that role's 2023 postings that list the skill. Brighter means more common. Hover a cell for details.
        </p>
        <Heatmap rows={history.by_family.families} cols={history.by_family.skills} values={history.by_family.share} rowColor={colorFor} />
      </Card>

      <Card className="rise p-6" spotlight={false} style={vars({ "--i": 4 })}>
        <h2 className="font-display text-xl font-semibold">Month by month in 2023</h2>
        <p className="t-muted mb-4 mt-1 text-sm">Share of each month's postings that list the skill. Click a skill to show or hide its line; hover the chart to read values.</p>
        <div className="mb-5 flex flex-wrap gap-2">
          {trendSkills.map((skill, index) => (
            <Chip key={skill} color={SKILL_PALETTE[index % SKILL_PALETTE.length]} active={shown.includes(skill)} onClick={() => toggle(skill)}>
              {skill}
            </Chip>
          ))}
        </div>
        {trends.error && !trends.data ? <p className="t-muted">{trends.error}</p> : !trends.data ? <Skeleton className="h-64" /> : <LineChart series={series} />}
      </Card>
    </div>
  );
}

function ShiftRow({ item, scale, color }: { item: SkillShift; scale: number; color: string }) {
  const ready = useReady();
  const before = (item.ref_share / scale) * 100;
  const now = (item.cur_share / scale) * 100;
  return (
    <li>
      <div className="flex items-baseline justify-between gap-3 text-sm">
        <span className="font-medium">{item.skill}</span>
        <span className="tabular-nums">
          <span className="t-dim">{fmtPct(item.ref_share)} →</span>{" "}
          <span className="font-semibold" style={{ color }}>
            {fmtPct(item.cur_share)}
          </span>
        </span>
      </div>
      <div className="relative mt-2 h-3.5">
        <div className="absolute inset-x-0 top-1/2 h-1 -translate-y-1/2 rounded-full bg-white/[0.07]" />
        <div
          className="absolute top-1/2 h-1 -translate-y-1/2 rounded-full transition-all duration-1000"
          style={{ left: `${Math.min(before, now)}%`, width: ready ? `${Math.abs(now - before)}%` : "0%", background: color }}
        />
        <span className="absolute top-1/2 h-3 w-3 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white/60 bg-[#0d0a13]" style={{ left: `${before}%` }} title="2023" />
        <span
          className="absolute top-1/2 h-3.5 w-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full transition-all duration-1000"
          style={{ left: ready ? `${now}%` : `${before}%`, background: color }}
          title="Live listings"
        />
      </div>
    </li>
  );
}

function ShiftList({ title, caption, items, color }: { title: string; caption: string; items: SkillShift[]; color: string }) {
  const scale = Math.max(...items.flatMap((item) => [item.ref_share, item.cur_share]), 0.05) * 1.1;
  return (
    <Card className="rise p-6" spotlight={false}>
      <h3 className="font-display text-lg font-semibold">{title}</h3>
      <p className="t-dim mb-5 mt-1 text-sm">{caption}</p>
      {items.length ? (
        <ul className="space-y-5">
          {items.map((item) => (
            <ShiftRow key={item.skill} item={item} scale={scale} color={color} />
          ))}
        </ul>
      ) : (
        <p className="t-muted text-sm">Nothing to show.</p>
      )}
    </Card>
  );
}

function shiftLabel(psi: number): string {
  return psi < 0.1 ? "small shift" : psi < 0.25 ? "moderate shift" : "large shift";
}

function Shift() {
  const drift = useApi(api.drift, []);
  const [family, setFamily] = useState<string | null>(null);

  if (drift.error && !drift.data) return <ErrorState message={drift.error} onRetry={drift.reload} />;
  if (!drift.data) return <Skeleton className="h-96" />;

  const report = drift.data.drift;
  const families = Object.keys(report.data_drift);
  if (!families.length) {
    return <EmptyState title="Not enough live data yet" text="A role needs at least 30 live postings before its skills can be compared with 2023." />;
  }
  const active = family && families.includes(family) ? family : families[0];
  const info = report.data_drift[active];
  const color = colorFor(active);

  return (
    <div className="space-y-6">
      <div className="notice rise" style={vars({ "--c": "var(--violet)" })}>
        <Info size={20} className="mt-0.5 shrink-0" />
        <div className="space-y-1.5 text-sm">
          {drift.data.notes.map((note) => (
            <p key={note}>{note}</p>
          ))}
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <span className="t-dim mr-1 text-sm">Role</span>
        {families.map((item) => (
          <Chip key={item} color={colorFor(item)} active={item === active} onClick={() => setFamily(item)}>
            {item}
          </Chip>
        ))}
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card className="rise p-5" spotlight={false}>
          <p className="t-muted text-sm">2023 postings of this role</p>
          <p className="font-display mt-1 text-3xl font-bold tabular-nums">{fmtInt(info.n_ref)}</p>
        </Card>
        <Card className="rise p-5" spotlight={false} style={vars({ "--i": 1 })}>
          <p className="t-muted text-sm">Live postings of this role</p>
          <p className="font-display mt-1 text-3xl font-bold tabular-nums">{fmtInt(info.n_live)}</p>
        </Card>
        <Card className="rise p-5" spotlight={false} style={vars({ "--i": 2 })}>
          <p className="t-muted text-sm">Overall skill shift (PSI)</p>
          <p className="font-display mt-1 text-3xl font-bold tabular-nums" style={{ color }}>
            {info.mean_psi.toFixed(2)} <span className="t-muted text-base font-normal">{shiftLabel(info.mean_psi)}</span>
          </p>
        </Card>
      </div>

      <p className="t-muted flex flex-wrap items-center gap-4 px-1 text-sm">
        <span className="inline-flex items-center gap-2">
          <span className="h-3 w-3 rounded-full border-2 border-white/60" /> 2023
        </span>
        <span className="inline-flex items-center gap-2">
          <span className="h-3.5 w-3.5 rounded-full" style={{ background: color }} /> live listings today
        </span>
        <span className="t-dim">Percent of postings of this role that list the skill.</span>
      </p>

      <div className="grid gap-6 lg:grid-cols-2">
        <ShiftList title="Asked for more often now" caption="Rising skills. These are the stronger findings." items={info.up} color="var(--mint)" />
        <ShiftList title="Asked for less often now" caption="Weaker evidence: our live extraction finds fewer skills per posting, which pushes every live share down." items={info.down} color="var(--coral)" />
      </div>

      {report.not_comparable_skills && report.not_comparable_skills.length > 0 && (
        <p className="t-dim px-1 text-sm">Not compared (ordinary words or hard to match in free text): {report.not_comparable_skills.join(", ")}.</p>
      )}
    </div>
  );
}

export default function Skills() {
  const [tab, setTab] = useState<"landscape" | "shift">("landscape");
  return (
    <div>
      <PageHeader
        eyebrow="Skills intelligence"
        color="var(--mint)"
        title={
          <>
            Which skills matter, <span className="gradient-text">then and now</span>
          </>
        }
        subtitle="What employers asked for in 2023, and how today's listings differ."
      />

      <HowTo
        steps={[
          <>Start with <strong>2023 landscape</strong>: the most asked-for skills, skills that appear together (python + sql), which skills belong to which role, and how they moved month by month.</>,
          <>Switch to <strong>Then vs now</strong> and pick a role. Each row shows how often a skill was listed in 2023 (hollow dot) and in today's live listings (filled dot).</>,
          <>Hover over bars, cells and charts for the exact numbers.</>,
        ]}
      />

      <div className="seg my-6" role="group" aria-label="Skills view">
        <button type="button" aria-pressed={tab === "landscape"} onClick={() => setTab("landscape")}>
          2023 landscape
        </button>
        <button type="button" aria-pressed={tab === "shift"} onClick={() => setTab("shift")}>
          Then vs now
        </button>
      </div>

      {tab === "landscape" ? <Landscape /> : <Shift />}
    </div>
  );
}