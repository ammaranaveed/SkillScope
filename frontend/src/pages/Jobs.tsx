import { useState } from "react";
import { ArrowUpRight, Building2, Clock, MapPin, Search } from "lucide-react";
import { api } from "../api";
import { HowTo } from "../components/Help";
import { Card, Chip, EmptyState, ErrorState, PageHeader, Skeleton, vars } from "../components/ui";
import { colorFor } from "../lib/families";
import { fmtInt, timeAgo } from "../lib/format";
import { useApi, useDebounced } from "../lib/hooks";
import type { JobItem } from "../types";

interface Filters {
  q: string;
  source: string;
  family: string;
  skill: string;
  remote: "any" | "remote" | "onsite";
}

const INITIAL: Filters = { q: "", source: "", family: "", skill: "", remote: "any" };
const PAGE_SIZES = [12, 24, 48];

function JobCard({ job, index }: { job: JobItem; index: number }) {
  return (
    <Card lift className="rise p-5" style={vars({ "--i": Math.min(index, 8) })}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="font-display text-lg font-semibold leading-snug">{job.title}</h3>
          <p className="t-muted mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
            {job.company && (
              <span className="inline-flex items-center gap-1.5">
                <Building2 size={14} /> {job.company}
              </span>
            )}
            {job.location && (
              <span className="inline-flex items-center gap-1.5">
                <MapPin size={14} /> {job.location}
              </span>
            )}
            {job.posted_at && (
              <span className="inline-flex items-center gap-1.5">
                <Clock size={14} /> {timeAgo(job.posted_at)}
              </span>
            )}
          </p>
        </div>
        <a className="btn btn-ghost btn-sm" href={job.url} target="_blank" rel="noopener noreferrer">
          View on {job.source_name} <ArrowUpRight size={15} />
        </a>
      </div>
      <div className="mt-3.5 flex flex-wrap gap-2">
        {job.role_family && <Chip color={colorFor(job.role_family)}>{job.role_family}</Chip>}
        {job.remote && <Chip color="var(--mint)">Remote</Chip>}
        {job.skills.slice(0, 6).map((skill) => (
          <Chip key={skill}>{skill}</Chip>
        ))}
        {job.skills.length > 6 && <Chip>+{job.skills.length - 6} more</Chip>}
      </div>
    </Card>
  );
}

export default function Jobs() {
  const [filters, setFilters] = useState<Filters>(INITIAL);
  const [offset, setOffset] = useState(0);
  const [pageSize, setPageSize] = useState(12);
  const debouncedQuery = useDebounced(filters.q, 350);

  const options = useApi(api.jobFilters, []);
  const jobs = useApi(
    () =>
      api.jobs({
        q: debouncedQuery,
        source: filters.source,
        family: filters.family,
        skill: filters.skill,
        remote: filters.remote === "any" ? null : filters.remote === "remote",
        limit: pageSize,
        offset,
      }),
    [debouncedQuery, filters.source, filters.family, filters.skill, filters.remote, offset, pageSize],
  );

  const update = (patch: Partial<Filters>) => {
    setFilters((previous) => ({ ...previous, ...patch }));
    setOffset(0);
  };
  const goTo = (next: number) => {
    setOffset(next);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const total = jobs.data?.total ?? 0;
  const from = total ? offset + 1 : 0;
  const to = Math.min(offset + pageSize, total);
  const filtersActive = JSON.stringify(filters) !== JSON.stringify(INITIAL);

  return (
    <div>
      <PageHeader
        eyebrow="Explore jobs"
        color="var(--amber)"
        title={
          <>
            Fresh listings, <span className="gradient-text">filtered your way</span>
          </>
        }
        subtitle="Search live postings by title, skill, role and more. Every card links to the original posting."
      />

      <HowTo
        steps={[
          <>Type a word from the job title in the search box, for example “data engineer”.</>,
          <>Click a <strong>Role</strong> chip (its colour is the role) or a <strong>Skill</strong> chip to keep only matching jobs. Click it again to switch it off.</>,
          <>Use <strong>Remote / On-site</strong> and the <strong>source</strong> menu to narrow it down. “Clear all filters” resets everything.</>,
          <>The number of pages depends on your filters: fewer filters mean more pages. Use “Per page” to see more jobs at once, and “View on …” to open the original ad.</>,
        ]}
      />

      <Card className="rise mb-6 mt-6 p-5 sm:p-6" spotlight={false} style={vars({ "--i": 1 })}>
        <div className="grid gap-3 md:grid-cols-[1fr_auto_auto]">
          <div className="relative">
            <Search className="t-dim pointer-events-none absolute left-4 top-1/2 -translate-y-1/2" size={18} />
            <input
              className="input"
              style={{ paddingLeft: 44 }}
              type="search"
              placeholder="Search job titles, for example “data engineer”"
              aria-label="Search job titles"
              value={filters.q}
              onChange={(event) => update({ q: event.target.value })}
            />
          </div>
          <select className="input md:w-48" aria-label="Source" value={filters.source} onChange={(event) => update({ source: event.target.value })}>
            <option value="">All sources</option>
            {options.data?.sources.map((source) => (
              <option key={source.source} value={source.source}>
                {source.name} ({fmtInt(source.jobs)})
              </option>
            ))}
          </select>
          <div className="seg" role="group" aria-label="Work location">
            {(["any", "remote", "onsite"] as const).map((value) => (
              <button key={value} type="button" aria-pressed={filters.remote === value} onClick={() => update({ remote: value })}>
                {value === "any" ? "Any" : value === "remote" ? "Remote" : "On-site"}
              </button>
            ))}
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-2">
          <span className="t-dim mr-1 text-sm">Role</span>
          {options.data?.families.map((family) => (
            <Chip key={family} color={colorFor(family)} active={filters.family === family} onClick={() => update({ family: filters.family === family ? "" : family })}>
              {family}
            </Chip>
          ))}
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span className="t-dim mr-1 text-sm">Skill</span>
          {options.data?.top_skills.slice(0, 14).map((skill) => (
            <Chip key={skill} color="var(--pink)" active={filters.skill === skill} onClick={() => update({ skill: filters.skill === skill ? "" : skill })}>
              {skill}
            </Chip>
          ))}
        </div>
        {filtersActive && (
          <button type="button" className="btn btn-ghost btn-sm mt-4" onClick={() => update(INITIAL)}>
            Clear all filters
          </button>
        )}
      </Card>

      {jobs.error && !jobs.data ? (
        <ErrorState message={jobs.error} onRetry={jobs.reload} />
      ) : !jobs.data ? (
        <div className="space-y-4">
          {[0, 1, 2, 3].map((n) => (
            <Skeleton key={n} className="h-36" />
          ))}
        </div>
      ) : jobs.data.items.length === 0 ? (
        <EmptyState
          title="No jobs match these filters"
          text="Try a broader search, remove a skill, or switch the source back to all."
          action={
            <button type="button" className="btn btn-primary" onClick={() => update(INITIAL)}>
              Clear filters
            </button>
          }
        />
      ) : (
        <>
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3 px-1">
            <p className="t-muted text-sm" aria-live="polite">
              Showing {fmtInt(from)}–{fmtInt(to)} of {fmtInt(total)} jobs
            </p>
            <label className="t-muted flex items-center gap-2 text-sm">
              Per page
              <select
                className="input"
                style={{ width: "auto", paddingTop: ".45rem", paddingBottom: ".45rem" }}
                value={pageSize}
                onChange={(event) => {
                  setPageSize(Number(event.target.value));
                  setOffset(0);
                }}
              >
                {PAGE_SIZES.map((size) => (
                  <option key={size} value={size}>
                    {size}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <div className={`space-y-4 transition-opacity duration-300 ${jobs.loading ? "opacity-50" : "opacity-100"}`}>
            {jobs.data.items.map((job, index) => (
              <JobCard key={job.id} job={job} index={index} />
            ))}
          </div>
          <div className="mt-8 flex items-center justify-between gap-3">
            <button type="button" className="btn btn-ghost" disabled={offset === 0 || jobs.loading} onClick={() => goTo(Math.max(0, offset - pageSize))}>
              ← Previous
            </button>
            <span className="t-dim text-sm">
              Page {Math.floor(offset / pageSize) + 1} of {Math.max(1, Math.ceil(total / pageSize))}
            </span>
            <button type="button" className="btn btn-ghost" disabled={offset + pageSize >= total || jobs.loading} onClick={() => goTo(offset + pageSize)}>
              Next →
            </button>
          </div>
          <p className="t-dim mt-6 text-center text-sm">
            Listings courtesy of {jobs.data.attribution.map((credit) => credit.name).join(" and ") || "Arbeitnow and Remotive"}. Click a card to read the original posting.
          </p>
        </>
      )}
    </div>
  );
}