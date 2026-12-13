import type { ReactNode } from "react";
import { Info } from "lucide-react";

/** A collapsible "how to use this page" box with numbered steps. */
export function HowTo({ title = "How to use this page", steps }: { title?: string; steps: ReactNode[] }) {
  return (
    <details className="howto rise" open>
      <summary>
        <Info size={18} className="shrink-0" style={{ color: "var(--amber)" }} />
        {title}
      </summary>
      <div className="howto-body">
        <ol className="space-y-2.5">
          {steps.map((step, index) => (
            <li key={index} className="flex gap-3 text-[0.95rem]">
              <span className="step-num" style={{ width: 24, height: 24, fontSize: "0.75rem" }}>
                {index + 1}
              </span>
              <span className="t-muted">{step}</span>
            </li>
          ))}
        </ol>
      </div>
    </details>
  );
}

const TERMS: [string, string][] = [
  ["Role family", "A group of similar job titles: Data Analyst, Data Engineer, Data Scientist, Machine Learning Engineer, Software Engineer, Business Analyst or Cloud Engineer."],
  ["Skill share", "The percentage of postings that list a skill. 40% means 4 out of 10 postings mention it."],
  ["Ranking score", "A number that orders the model's options: higher ranks higher. It is not a probability and can be negative."],
  ["Macro-F1", "A score from 0 to 1 that treats every role equally, even rare ones. Always guessing the most common role scores close to 0; higher is better."],
  ["Held-out test set", "Postings from Oct-Dec 2023 that the model never saw while learning or tuning. It is scored once, at the end."],
  ["Distribution shift", "Today's mix of skills and roles differs from 2023. We cannot say it is only time: the data source changed too."],
  ["Weak label", "A role guessed from the job title with keyword rules. Used only to check the model on live data."],
  ["95% interval", "The range in which the true score most likely lies. A short range means a trustworthy number."],
];

export function Glossary() {
  return (
    <details className="howto rise">
      <summary>Words used in this app, in plain language</summary>
      <dl className="howto-body grid gap-4 sm:grid-cols-2">
        {TERMS.map(([term, meaning]) => (
          <div key={term}>
            <dt className="font-semibold">{term}</dt>
            <dd className="t-muted mt-0.5 text-sm">{meaning}</dd>
          </div>
        ))}
      </dl>
    </details>
  );
}