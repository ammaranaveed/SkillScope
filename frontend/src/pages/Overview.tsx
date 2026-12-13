import { Activity, ArrowRight, Briefcase, Cpu, Database, ExternalLink, Layers, Sparkles, TrendingUp } from "lucide-react";
import { api } from "../api";
import { BarList, ColumnChart, Donut } from "../components/charts";
import { Glossary } from "../components/Help";
import { Card, Chip, ErrorState, Skeleton, StatCard, vars } from "../components/ui";
import { colorFor, SKILL_PALETTE } from "../lib/families";
import { fmtInt, fmtPct, monthShort, timeAgo } from "../lib/format";
import { useApi } from "../lib/hooks";

const GUIDE = [
  { href: "#/jobs", title: "Explore jobs", text: "Browse live postings. Filter by role, skill or remote work, then open the original ad.", color: "var(--amber)", Icon: Briefcase },
  { href: "#/skills", title: "Skills", text: "See which skills were asked for in 2023, which come in pairs, and which are rising today.", color: "var(--mint)", Icon: TrendingUp },
  { href: "#/predict", title: "Role predictor", text: "Type a job title and some skills. Two models suggest the closest roles.", color: "var(--pink)", Icon: Sparkles },
  { href: "#/lab", title: "Model lab", text: "Check how good the models are, how they were tested, and when data was last synced.", color: "var(--violet)", Icon: Cpu },
];

function OverviewSkeleton() {
  return (
    <div className="space-y-6">
      <Skeleton className="h-64" />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[0, 1, 2, 3].map((n) => (
          <Skeleton key={n} className="h-32" />
        ))}
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <Skeleton className="h-80" />
        <Skeleton className="h-80" />
      </div>
    </div>
  );
}

export default function Overview() {
  const { data, error, reload } = useApi(api.overview, []);

  if (error && !data) return <ErrorState message={error} onRetry={reload} />;
  if (!data) return <OverviewSkeleton />;

  const live = data.live;
  const hist = data.historical;

  const syncTimes = Object.values(live.last_successful_sync)
    .filter((time): time is string => Boolean(time))
    .sort();
  const latestSync = syncTimes.length ? syncTimes[syncTimes.length - 1] : null;

  return (
    <div className="space-y-6">
      {/* Hero */}
      <Card className="rise p-7 sm:p-9">
        <div className="mb-4 flex flex-wrap items-center gap-2">
          <Chip color="var(--mint)">
            <span className="status-dot" style={vars({ "--dot": "var(--mint)" })} />
            Live data synced {timeAgo(latestSync)}
          </Chip>
          <Chip color="var(--amber)">{fmtInt(live.total_jobs)} postings tracked</Chip>
          {live.posted_range && (
            <Chip color="var(--pink)">
              Posted {new Date(live.posted_range.from).toLocaleDateString("en-GB", { day: "numeric", month: "short" })} to{" "}
              {new Date(live.posted_range.to).toLocaleDateString("en-GB", { day: "numeric", month: "short" })}
            </Chip>
          )}
        </div>
        <h1 className="font-display text-3xl font-bold leading-tight sm:text-4xl lg:text-[2.6rem]">
          The data job market, <span className="gradient-text">skill by skill</span>
        </h1>
        <p className="t-muted mt-4 max-w-2xl text-base sm:text-lg">
          SkillScope compares job postings from 2023 with recently posted live listings, shows which skills are rising,
          and suggests which role a set of skills points to.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <a href="#/predict" className="btn btn-primary">
            Try the role predictor <ArrowRight size={18} />
          </a>
          <a href="#/skills" className="btn btn-ghost">
            See rising skills
          </a>
        </div>
      </Card>

      {/* Where to go */}
      <section aria-label="Where to go next">
        <h2 className="font-display mb-3 px-1 text-lg font-semibold">New here? Start with one of these</h2>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {GUIDE.map(({ href, title, text, color, Icon }, index) => (
            <a key={href} href={href} className="block">
              <Card lift className="rise h-full p-5" style={vars({ "--i": index + 1 })}>
                <span className="grid h-10 w-10 place-items-center rounded-xl" style={{ background: `color-mix(in srgb, ${color} 16%, transparent)`, color }}>
                  <Icon size={20} />
                </span>
                <h3 className="font-display mt-3 text-lg font-semibold">{title}</h3>
                <p className="t-muted mt-1 text-sm">{text}</p>
              </Card>
            </a>
          ))}
        </div>
      </section>

      {/* KPIs */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard index={1} label="Live job postings" value={live.total_jobs} color="var(--coral)" icon={<Briefcase size={20} />} hint={`from ${live.by_source.length} sources`} />
        <StatCard index={2} label="Mention a known skill" value={live.share_with_skills * 100} suffix="%" color="var(--amber)" icon={<Layers size={20} />} hint={`${fmtInt(live.jobs_with_skills)} postings`} />
        <StatCard index={3} label="In data & software roles" value={live.labelled_jobs} color="var(--mint)" icon={<Activity size={20} />} hint={`${fmtPct(live.total_jobs ? live.labelled_jobs / live.total_jobs : 0)} of live postings`} />
        <StatCard index={4} label="2023 postings studied" value={hist?.totals.rows ?? 0} color="var(--pink)" icon={<Database size={20} />} hint={hist ? `${hist.period.start} to ${hist.period.end}` : "summary not built yet"} />
      </div>

      {/* Roles and skills */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="rise p-6" style={vars({ "--i": 5 })}>
          <h2 className="font-display text-xl font-semibold">Roles in the live listings</h2>
          <p className="t-muted mb-5 mt-1 text-sm">Postings whose title clearly matches one of our role families.</p>
          {live.role_families.length ? (
            <Donut
              slices={live.role_families.map((family) => ({ label: family.label, value: family.count, color: colorFor(family.label) }))}
              centerValue={fmtInt(live.labelled_jobs)}
              centerLabel="matched postings"
            />
          ) : (
            <p className="t-muted">No postings match a role family yet.</p>
          )}
          <p className="t-dim mt-5 text-sm">{fmtInt(live.outside_families)} other postings are outside these roles.</p>
        </Card>

        <Card className="rise p-6" style={vars({ "--i": 6 })}>
          <h2 className="font-display text-xl font-semibold">Skills asked for right now</h2>
          <p className="t-muted mb-5 mt-1 text-sm">Share of live postings (with at least one known skill) that list each skill.</p>
          <BarList
            items={live.top_skills.slice(0, 8).map((item, index) => ({
              label: item.skill,
              value: item.share,
              display: fmtPct(item.share),
              color: SKILL_PALETTE[index % SKILL_PALETTE.length],
            }))}
          />
        </Card>
      </div>

      {/* 2023 and sources */}
      <div className="grid gap-6 lg:grid-cols-5">
        <Card className="rise p-6 lg:col-span-3" style={vars({ "--i": 7 })}>
          <h2 className="font-display text-xl font-semibold">The 2023 dataset, month by month</h2>
          <p className="t-muted mb-5 mt-1 text-sm">Postings per month in the historical dataset the models learned from.</p>
          {hist ? (
            <ColumnChart items={hist.monthly_postings.map((entry) => ({ label: monthShort(entry.month), value: entry.count }))} color="var(--pink)" />
          ) : (
            <p className="t-muted">
              Run <code className="rounded bg-white/10 px-1.5 py-0.5">python scripts/build_historical_summary.py</code> to show this chart.
            </p>
          )}
        </Card>

        <Card className="rise p-6 lg:col-span-2" style={vars({ "--i": 8 })}>
          <h2 className="font-display text-xl font-semibold">Data sources</h2>
          <ul className="mt-4 space-y-3">
            {live.by_source.map((source) => (
              <li key={source.source} className="rounded-2xl border border-white/10 bg-white/[0.03] p-4 transition hover:bg-white/[0.07]">
                <div className="flex items-center justify-between gap-3">
                  <a href={source.url} target="_blank" rel="noopener noreferrer" className="font-display inline-flex items-center gap-1.5 font-semibold hover:underline">
                    {source.name} <ExternalLink size={14} />
                  </a>
                  <span className="t-muted text-sm tabular-nums">{fmtInt(source.jobs)} jobs</span>
                </div>
                <p className="t-dim mt-1 text-sm">
                  {fmtInt(source.with_skills)} with skills · {fmtInt(source.remote_jobs)} remote · synced {timeAgo(live.last_successful_sync[source.source])}
                </p>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      <Glossary />

      <div className="t-dim space-y-1 px-1 text-sm">
        {data.notes.map((note) => (
          <p key={note}>{note}</p>
        ))}
        <p>Listings link back to their original source: {data.attribution.map((credit) => credit.name).join(" and ")}.</p>
      </div>
    </div>
  );
}