import type { ReactNode } from "react";
import { Info } from "lucide-react";
import { api } from "../api";
import { BarList, IntervalBar } from "../components/charts";
import { HowTo } from "../components/Help";
import { Card, Chip, ErrorState, PageHeader, Skeleton, vars } from "../components/ui";
import { fmtInt, fmtPct, timeAgo } from "../lib/format";
import { useApi } from "../lib/hooks";
import type { ModelInfo, SyncRun } from "../types";

const SET_COLORS: Record<string, string> = { A: "var(--amber)", B: "var(--pink)", C: "var(--mint)" };

function Section({ title, subtitle, children }: { title: string; subtitle: string; children: ReactNode }) {
  return (
    <section className="mt-12">
      <h2 className="font-display text-2xl font-semibold">{title}</h2>
      <p className="t-muted mb-5 mt-1 max-w-3xl">{subtitle}</p>
      {children}
    </section>
  );
}

function Problem({ message }: { message: string }) {
  return (
    <div className="notice" style={vars({ "--c": "var(--amber)" })}>
      <Info size={20} className="mt-0.5 shrink-0" />
      <p className="text-sm">{message}</p>
    </div>
  );
}

const period = (range: string[] | null) => (range ? `${range[0]} to ${range[1]}` : "");
const shortDate = (iso: string) => new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });

function ModelCard({ model, accent, index }: { model: ModelInfo; accent: string; index: number }) {
  const f1 = model.test_metrics?.macro_f1;
  const baseline = model.majority_baseline?.macro_f1;
  const facts: [string, string][] = [
    ["Test accuracy", model.test_metrics ? fmtPct(model.test_metrics.accuracy, 1) : "-"],
    ["Cross-validation macro-F1", model.cv_macro_f1 !== null ? model.cv_macro_f1.toFixed(3) : "-"],
    ["Learned from", model.train_rows !== null ? `${fmtInt(model.train_rows)} postings (${period(model.train_period)})` : "-"],
    ["Tested on", model.test_rows !== null ? `${fmtInt(model.test_rows)} postings (${period(model.test_period)})` : "-"],
    ["Best settings", model.params ? Object.entries(model.params).map(([key, value]) => `${key}=${String(value)}`).join(", ") : "-"],
    ["Trained on", model.trained_at_utc ? shortDate(model.trained_at_utc) : "-"],
    ["File size", model.file_size_kb !== null ? `${model.file_size_kb} KB` : "-"],
    ["scikit-learn version", model.sklearn_version ?? "-"],
  ];
  return (
    <Card lift className="rise p-6" style={vars({ "--i": index })}>
      <div className="flex flex-wrap items-center gap-2">
        <Chip color={model.available ? "var(--mint)" : "var(--coral)"}>{model.available ? "Active" : "Missing"}</Chip>
        {model.classifier && <Chip color={accent}>{model.classifier}</Chip>}
      </div>
      <h3 className="font-display mt-3 text-xl font-semibold">{model.description}</h3>
      {f1 !== undefined && baseline !== undefined && (
        <div className="mt-5">
          <BarList
            max={1}
            items={[
              { label: "This model (test macro-F1)", value: f1, display: f1.toFixed(2), color: accent },
              { label: "Always guessing the most common role", value: baseline, display: baseline.toFixed(2), color: "rgba(255,255,255,0.3)" },
            ]}
          />
        </div>
      )}
      <dl className="mt-6 grid gap-x-6 gap-y-3 text-sm sm:grid-cols-2">
        {facts.map(([label, value]) => (
          <div key={label}>
            <dt className="t-dim">{label}</dt>
            <dd className="font-medium">{value}</dd>
          </div>
        ))}
      </dl>
    </Card>
  );
}

function statusColor(status: string | null): string {
  if (status === "success") return "var(--mint)";
  if (status === "failed") return "var(--coral)";
  if (status === "running") return "var(--amber)";
  return "var(--muted)";
}

export default function Lab() {
  const models = useApi(api.models, []);
  const drift = useApi(api.drift, []);
  const sync = useApi(api.syncStatus, []);

  return (
    <div>
      <PageHeader
        eyebrow="Model lab"
        color="var(--violet)"
        title={
          <>
            How good are the models, and <span className="gradient-text">how fresh is the data?</span>
          </>
        }
        subtitle="Everything here is read from saved reports and the database. Nothing on this page changes the data."
      />

      <HowTo
        steps={[
          <><strong>The models:</strong> what each one does, its score on data it never saw (test macro-F1), and when it was trained.</>,
          <><strong>Scores on 2023 and on live data:</strong> the same model tested in three settings. The dot is the score; the soft bar is the 95% interval (shorter = more trustworthy).</>,
          <><strong>Rule check:</strong> live jobs have no official role label, so roles are guessed from titles with rules. This shows how well those rules match the 2023 dataset.</>,
          <><strong>Data pipeline:</strong> when each source was last downloaded and what happened. Syncing and training are run from the command line, not from this page.</>,
        ]}
      />

      <Section title="The models" subtitle="Two models answer different questions. Both are scikit-learn Pipelines saved with joblib and reloaded by the API.">
        {models.error && !models.data ? (
          <ErrorState message={models.error} onRetry={models.reload} />
        ) : !models.data ? (
          <Skeleton className="h-96" />
        ) : (
          <div className="grid gap-6 lg:grid-cols-2">
            {models.data.models.map((model, index) => (
              <ModelCard key={model.track} model={model} accent={model.track === "skills_only" ? "var(--pink)" : "var(--amber)"} index={index} />
            ))}
          </div>
        )}
      </Section>

      <Section
        title="Scores on 2023 and on live data"
        subtitle="Set A and B use 2023 postings from Oct-Dec that the model never saw. Set C uses today's live listings. The three sets contain different mixes of roles, so compare them with care."
      >
        {drift.error && !drift.data ? (
          <Problem message={drift.error} />
        ) : !drift.data ? (
          <Skeleton className="h-80" />
        ) : (
          <div className="space-y-4">
            {Object.keys(drift.data.drift.settings)
              .sort()
              .map((key) => {
                const setting = drift.data!.drift.settings[key];
                const rows = [
                  { label: "Deployed model", result: setting.deployed },
                  { label: "Text-only twin", result: setting["text-only twin"] },
                ];
                return (
                  <div key={key} className="rise rounded-2xl border border-white/10 bg-white/[0.03] p-5">
                    <div className="flex flex-wrap items-center gap-2">
                      <Chip color={SET_COLORS[key] ?? "var(--muted)"}>Set {key}</Chip>
                      <span className="font-medium">{setting.description}</span>
                    </div>
                    <div className="mt-4 grid gap-6 md:grid-cols-2">
                      {rows.map(({ label, result }) => (
                        <div key={label}>
                          <p className="t-muted text-sm">
                            {label} · {fmtInt(result.n)} postings
                          </p>
                          <p className="font-display mt-1 text-2xl font-bold tabular-nums">
                            {result.macro_f1.toFixed(3)} <span className="t-dim text-sm font-normal">macro-F1</span>
                          </p>
                          <div className="mt-2">
                            <IntervalBar value={result.macro_f1} low={result.macro_f1_ci[0]} high={result.macro_f1_ci[1]} color={SET_COLORS[key] ?? "var(--muted)"} />
                          </div>
                          <p className="t-dim mt-1.5 text-xs">
                            95% interval {result.macro_f1_ci[0].toFixed(3)} to {result.macro_f1_ci[1].toFixed(3)} · accuracy {result.accuracy.toFixed(3)}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                );
              })}
            <p className="t-dim px-1 text-sm">
              The “text-only twin” is the same model trained without extra details such as work schedule. If it scores like the deployed model, those details are not what explains the results.
            </p>
          </div>
        )}
      </Section>

      <Section
        title="Rule check"
        subtitle="How often the title rules agree with the 2023 dataset's own labels. Roles below the threshold are left out of the live evaluation."
      >
        {drift.error && !drift.data ? (
          <Problem message={drift.error} />
        ) : !drift.data ? (
          <Skeleton className="h-72" />
        ) : !drift.data.weak_label_validation ? (
          <Problem message="Run: python scripts/validate_weak_labels.py" />
        ) : (
          (() => {
            const check = drift.data.weak_label_validation;
            return (
              <Card className="rise p-6" spotlight={false}>
                <BarList
                  max={100}
                  items={Object.entries(check.precision)
                    .sort((a, b) => b[1] - a[1])
                    .map(([family, value]) => ({
                      label: family,
                      value,
                      display: `${value.toFixed(1)}%`,
                      color: value >= check.min_precision ? "var(--mint)" : "var(--amber)",
                    }))}
                />
                <div className="mt-5 flex flex-wrap items-center gap-2">
                  <span className="t-dim text-sm">Threshold {check.min_precision.toFixed(0)}%</span>
                  {check.reliable.map((family) => (
                    <Chip key={family} color="var(--mint)">
                      {family} · used
                    </Chip>
                  ))}
                  {check.unvalidated.map((family) => (
                    <Chip key={family} color="var(--amber)">
                      {family} · left out
                    </Chip>
                  ))}
                </div>
              </Card>
            );
          })()
        )}
      </Section>

      <Section title="Data pipeline" subtitle="When each live source was last downloaded, and the most recent runs.">
        {sync.error && !sync.data ? (
          <ErrorState message={sync.error} onRetry={sync.reload} />
        ) : !sync.data ? (
          <Skeleton className="h-72" />
        ) : (
          <div className="space-y-6">
            <div className="grid gap-4 md:grid-cols-2">
              {sync.data.sources.map((source, index) => (
                <Card key={source.source} lift className="rise p-5" style={vars({ "--i": index })}>
                  <div className="flex items-center justify-between gap-3">
                    <a href={source.url} target="_blank" rel="noopener noreferrer" className="font-display text-lg font-semibold hover:underline">
                      {source.name}
                    </a>
                    <Chip color={statusColor(source.last_run_status)}>{source.last_run_status ?? "never run"}</Chip>
                  </div>
                  <p className="font-display mt-3 text-3xl font-bold tabular-nums">
                    {fmtInt(source.jobs)} <span className="t-muted text-base font-normal">jobs stored</span>
                  </p>
                  <p className="t-dim mt-1 text-sm">Last successful sync: {timeAgo(source.last_successful_sync)}</p>
                  {source.last_run_error && <p className="mt-2 text-sm" style={{ color: "var(--coral)" }}>{source.last_run_error}</p>}
                </Card>
              ))}
            </div>

            <Card className="rise p-6" spotlight={false}>
              <h3 className="font-display mb-4 text-lg font-semibold">Recent sync runs</h3>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[560px] text-left text-sm">
                  <thead className="t-dim text-xs uppercase tracking-wider">
                    <tr>
                      {["When", "Source", "Status", "Downloaded", "New", "Already known", "Invalid"].map((heading) => (
                        <th key={heading} className="pb-3 pr-4 font-semibold">
                          {heading}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {sync.data.recent_runs.map((run: SyncRun) => (
                      <tr key={run.id} className="border-t border-white/10 transition-colors hover:bg-white/[0.04]" title={run.error ?? undefined}>
                        <td className="py-2.5 pr-4">{timeAgo(run.finished_at ?? run.started_at)}</td>
                        <td className="pr-4 capitalize">{run.source}</td>
                        <td className="pr-4">
                          <Chip color={statusColor(run.status)}>{run.status}</Chip>
                        </td>
                        <td className="pr-4 tabular-nums">{fmtInt(run.fetched)}</td>
                        <td className="pr-4 tabular-nums">{fmtInt(run.inserted)}</td>
                        <td className="pr-4 tabular-nums">{fmtInt(run.already_known)}</td>
                        <td className="tabular-nums">{fmtInt(run.invalid)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>

            <div className="notice" style={vars({ "--c": "var(--violet)" })}>
              <Info size={20} className="mt-0.5 shrink-0" />
              <p className="text-sm">
                Syncing jobs and training models run from the command line (<code className="rounded bg-white/10 px-1.5 py-0.5">python scripts/sync_jobs.py</code>), not from this website, on purpose: public admin buttons would be a security risk.
              </p>
            </div>
          </div>
        )}
      </Section>
    </div>
  );
}