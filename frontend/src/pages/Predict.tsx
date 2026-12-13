import { useEffect, useRef, useState } from "react";
import type { KeyboardEvent } from "react";
import { RotateCcw, Sparkles, X } from "lucide-react";
import { api } from "../api";
import { HowTo } from "../components/Help";
import { Card, Chip, PageHeader, Spinner, vars } from "../components/ui";
import { colorFor } from "../lib/families";
import { useReady } from "../lib/hooks";
import type { PredictResponse, TrackResult } from "../types";

const EXAMPLES = [
  { name: "Data analyst", title: "Data Analyst", skills: ["sql", "excel", "tableau", "power bi"] },
  { name: "ML engineer", title: "Machine Learning Engineer", skills: ["python", "pytorch", "tensorflow", "aws", "docker"] },
  { name: "Data engineer", title: "Data Engineer", skills: ["python", "sql", "spark", "airflow", "kafka", "aws"] },
];
const SUGGESTIONS = ["python", "sql", "r", "aws", "azure", "excel", "tableau", "power bi", "spark", "java", "docker", "kubernetes", "pandas", "snowflake"];
const SCHEDULES = ["Full-time", "Contractor", "Part-time", "Internship"];

function addSkill(list: string[], raw: string): string[] {
  const skill = raw.trim().toLowerCase();
  if (!skill || skill.length > 60 || list.includes(skill) || list.length >= 50) return list;
  return [...list, skill];
}

function Role({ label }: { label: string }) {
  return (
    <span className="font-semibold" style={{ color: colorFor(label) }}>
      {label}
    </span>
  );
}

function TrackCard({ result, accent, kicker, index }: { result: TrackResult; accent: string; kicker: string; index: number }) {
  const ready = useReady();
  const scores = result.predictions.map((item) => item.score);
  const min = Math.min(...scores);
  const max = Math.max(...scores);

  return (
    <Card lift className="rise p-6" style={vars({ "--i": index })}>
      <p className="text-xs font-semibold uppercase tracking-widest" style={{ color: accent }}>
        {kicker}
      </p>
      <h3 className="font-display mt-1 text-xl font-semibold">{result.title}</h3>
      <ol className="mt-5 space-y-4">
        {result.predictions.map((item, rank) => {
          const width = max === min ? 100 : 28 + (72 * (item.score - min)) / (max - min);
          return (
            <li key={item.label}>
              <div className="flex items-center justify-between gap-3">
                <span className="flex items-center gap-3">
                  <span className="rank" style={rank === 0 ? { background: accent, color: "#140d12" } : undefined}>
                    {rank + 1}
                  </span>
                  <span className="font-medium">{item.label}</span>
                </span>
                <span className="t-dim text-xs tabular-nums" title="A ranking score used to order the options. It is not a probability.">
                  {item.score > 0 ? "+" : ""}
                  {item.score.toFixed(2)}
                </span>
              </div>
              <div className="bar-track mt-2">
                <div
                  className="bar-fill"
                  style={{
                    width: ready ? `${width}%` : "0%",
                    background: rank === 0 ? accent : "rgba(255,255,255,0.28)",
                    transitionDelay: `${rank * 120}ms`,
                  }}
                />
              </div>
            </li>
          );
        })}
      </ol>
      {result.test_macro_f1 !== null && (
        <p className="t-dim mt-5 text-xs">
          Test macro-F1 of this model on held-out 2023 data: {result.test_macro_f1.toFixed(2)}.
          {result.track === "title_skills" && " It scores about 0.96 on titles it saw in training and 0.79 on new titles."}
        </p>
      )}
    </Card>
  );
}

export default function Predict() {
  const [title, setTitle] = useState("");
  const [skills, setSkills] = useState<string[]>([]);
  const [draft, setDraft] = useState("");
  const [schedule, setSchedule] = useState("");
  const [remote, setRemote] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<PredictResponse | null>(null);
  const resultRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (result) resultRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [result]);

  const commitDraft = () => {
    setSkills((list) => addSkill(list, draft));
    setDraft("");
  };

  const onSkillKey = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === "Enter" || event.key === ",") {
      event.preventDefault();
      commitDraft();
    } else if (event.key === "Backspace" && !draft && skills.length) {
      setSkills((list) => list.slice(0, -1));
    }
  };

  const loadExample = (example: (typeof EXAMPLES)[number]) => {
    setTitle(example.title);
    setSkills(example.skills);
    setDraft("");
    setResult(null);
    setError(null);
  };

  const reset = () => {
    setTitle("");
    setSkills([]);
    setDraft("");
    setSchedule("");
    setRemote(false);
    setResult(null);
    setError(null);
  };

  const startOver = () => {
    reset();
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const submit = async () => {
    const finalSkills = draft.trim() ? addSkill(skills, draft) : skills;
    setSkills(finalSkills);
    setDraft("");
    setBusy(true);
    setError(null);
    try {
      setResult(await api.predict({ job_title: title, skills: finalSkills, schedule: schedule || null, remote }));
    } catch (caught) {
      setResult(null);
      setError(caught instanceof Error ? caught.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  };

  const nothingEntered = !title.trim() && !skills.length && !draft.trim();
  const skillsTop = result?.skills_only?.predictions[0]?.label;
  const titleTop = result?.title_skills?.predictions[0]?.label;

  return (
    <div>
      <PageHeader
        eyebrow="Role predictor"
        color="var(--pink)"
        title={
          <>
            Which role do these skills <span className="gradient-text">point to?</span>
          </>
        }
        subtitle="Enter a job title, some skills, or both. Two models answer independently, and we show where they agree."
      />

      <HowTo
        steps={[
          <>Click a yellow <strong>example</strong> to fill the form automatically, or type your own.</>,
          <>Write a <strong>job title</strong> and add <strong>skills</strong>: type a skill and press Enter, or click the “+ python” chips. You need at least a title or one skill.</>,
          <>Press <strong>Suggest roles</strong>. Two cards appear: the left one looks only at the skills, the right one at the title and skills. <strong>#1 is the closest role.</strong></>,
          <>Longer bar = ranked higher. The small number is a ranking score (it can be negative), not a percentage. Press <strong>Start over</strong> to clear the form.</>,
        ]}
      />

      <Card className="rise mt-6 p-6 sm:p-8" spotlight={false} style={vars({ "--i": 1 })}>
        <div className="mb-6 flex flex-wrap items-center gap-2">
          <span className="t-dim mr-1 text-sm">Try an example</span>
          {EXAMPLES.map((example) => (
            <Chip key={example.name} color="var(--amber)" onClick={() => loadExample(example)}>
              {example.name}
            </Chip>
          ))}
        </div>

        <div className="grid gap-6 lg:grid-cols-2">
          <div>
            <label htmlFor="job-title" className="mb-2 flex items-center gap-2 text-sm font-semibold">
              <span className="step-num" style={{ width: 22, height: 22, fontSize: "0.7rem" }}>1</span>
              Job title <span className="t-dim font-normal">(optional)</span>
            </label>
            <input id="job-title" className="input" maxLength={200} placeholder="for example: Senior Data Engineer" value={title} onChange={(event) => setTitle(event.target.value)} />
            <p className="t-dim mt-2 text-sm">The skills-only model never sees the title, so you can compare both views.</p>
          </div>

          <div>
            <label htmlFor="skill-input" className="mb-2 flex items-center gap-2 text-sm font-semibold">
              <span className="step-num" style={{ width: 22, height: 22, fontSize: "0.7rem" }}>2</span>
              Skills <span className="t-dim font-normal">(type, then press Enter)</span>
            </label>
            <div className="input flex min-h-[3.1rem] flex-wrap items-center gap-2" style={{ paddingTop: ".5rem", paddingBottom: ".5rem" }}>
              {skills.map((skill) => (
                <span key={skill} className="chip" style={vars({ "--c": "var(--mint)" })}>
                  {skill}
                  <button type="button" onClick={() => setSkills((list) => list.filter((item) => item !== skill))} aria-label={`Remove ${skill}`} className="grid place-items-center opacity-70 transition hover:opacity-100">
                    <X size={13} />
                  </button>
                </span>
              ))}
              <input
                id="skill-input"
                className="min-w-[8rem] flex-1 bg-transparent py-1 outline-none placeholder:text-[var(--dim)]"
                placeholder={skills.length ? "add another…" : "python, sql, aws…"}
                value={draft}
                onChange={(event) => setDraft(event.target.value)}
                onKeyDown={onSkillKey}
                onBlur={commitDraft}
              />
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              {SUGGESTIONS.filter((skill) => !skills.includes(skill))
                .slice(0, 10)
                .map((skill) => (
                  <Chip key={skill} onClick={() => setSkills((list) => addSkill(list, skill))}>
                    + {skill}
                  </Chip>
                ))}
            </div>
          </div>
        </div>

        <div className="mt-6 flex flex-wrap items-end gap-5">
          <div className="min-w-[10rem]">
            <label htmlFor="schedule" className="mb-2 flex items-center gap-2 text-sm font-semibold">
              <span className="step-num" style={{ width: 22, height: 22, fontSize: "0.7rem" }}>3</span>
              Schedule <span className="t-dim font-normal">(optional)</span>
            </label>
            <select id="schedule" className="input" value={schedule} onChange={(event) => setSchedule(event.target.value)}>
              <option value="">Not specified</option>
              {SCHEDULES.map((item) => (
                <option key={item}>{item}</option>
              ))}
            </select>
          </div>
          <div className="flex items-center gap-3 pb-3">
            <button type="button" role="switch" aria-checked={remote} aria-label="Remote role" className="switch" onClick={() => setRemote((value) => !value)} />
            <span className="text-sm font-medium">Remote role</span>
          </div>
          <div className="flex-1" />
          <button type="button" className="btn btn-ghost" onClick={startOver} disabled={nothingEntered && !result && !error}>
            <RotateCcw size={16} /> Start over
          </button>
          <button type="button" className="btn btn-primary" disabled={busy || nothingEntered} onClick={submit}>
            {busy ? <Spinner /> : <Sparkles size={18} />} {busy ? "Thinking…" : "Suggest roles"}
          </button>
        </div>
      </Card>

      <div ref={resultRef} className="scroll-mt-24" aria-live="polite">
        {error && (
          <div className="notice rise mt-6" style={vars({ "--c": "var(--coral)" })}>
            <span className="font-bold">!</span>
            <p>{error}</p>
          </div>
        )}

        {result && (
          <div key={JSON.stringify(result.skills_only?.predictions ?? result.title_skills?.predictions)} className="mt-6 space-y-5">
            <Card className="rise p-5" spotlight={false}>
              <p className="t-dim text-xs font-semibold uppercase tracking-widest">In plain words</p>
              <ul className="mt-2 space-y-1.5">
                {skillsTop && (
                  <li>
                    Judging only by the <strong>skills</strong>, the closest role is <Role label={skillsTop} />.
                  </li>
                )}
                {titleTop && (
                  <li>
                    Judging by the <strong>title</strong> (with the skills), the closest category is <Role label={titleTop} />.
                  </li>
                )}
              </ul>
            </Card>

            {result.family_agreement === true && (
              <div className="notice rise" style={vars({ "--c": "var(--mint)" })}>
                <Sparkles size={20} className="shrink-0" />
                <p>
                  <strong>Both models agree:</strong> this points to the <Role label={skillsTop ?? ""} /> family.
                </p>
              </div>
            )}
            {result.family_agreement === false && (
              <div className="notice rise" style={vars({ "--c": "var(--amber)" })}>
                <span className="font-bold">≠</span>
                <p>
                  <strong>The two models point to different role families.</strong> That is common when a title and a skill list tell different stories: compare both answers below.
                </p>
              </div>
            )}

            <div className="grid gap-5 lg:grid-cols-2">
              {result.skills_only && <TrackCard result={result.skills_only} accent="var(--pink)" kicker="Skills-based suggestion" index={1} />}
              {result.title_skills && <TrackCard result={result.title_skills} accent="var(--amber)" kicker="Title-based match" index={2} />}
            </div>

            {Object.entries(result.unavailable).map(([track, reason]) => (
              <Card key={track} className="rise p-5" spotlight={false}>
                <p className="t-muted text-sm">
                  <strong className="text-[var(--ink)]">{track === "skills_only" ? "Skills-based model" : "Title-based model"} was skipped:</strong> {reason}
                </p>
              </Card>
            ))}

            {(result.skills_used.length > 0 || result.unrecognised_skills.length > 0) && (
              <Card className="rise p-5" spotlight={false}>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="t-dim mr-1 text-sm">Skills the model recognised</span>
                  {result.skills_used.map((skill) => (
                    <Chip key={skill} color="var(--mint)">
                      {skill}
                    </Chip>
                  ))}
                  {result.unrecognised_skills.map((skill) => (
                    <Chip key={skill} title="Not in the model's vocabulary, so it was ignored">
                      {skill} · ignored
                    </Chip>
                  ))}
                </div>
              </Card>
            )}

            <ul className="t-dim list-disc space-y-1 pl-6 text-sm">
              {result.notes.map((note) => (
                <li key={note}>{note}</li>
              ))}
            </ul>

            <div className="flex justify-center pt-2">
              <button type="button" className="btn btn-ghost" onClick={startOver}>
                <RotateCcw size={16} /> Try another job
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}