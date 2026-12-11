"""Measure how the 2023-trained skills_only model behaves on live 2026 job listings.

Run from the project root (after validate_weak_labels.py and sync_jobs.py):
    python scripts/evaluate_drift.py

The weak-label rules are FROZEN (v3) before this script is run.
  A  2023 test period, dataset labels    -> the usual score, on the reliable families only
  B  2023 test period, our rule labels   -> A to B shows the effect of using our rules as labels
  C  live 2026 listings, our rule labels -> B to C mixes time, source and skill-extraction differences
Each setting scores two models: the deployed one (skills + metadata) and a text-only twin
(skills only), so metadata mismatches cannot be mistaken for market change.
Intervals are 95% bootstrap confidence intervals. Only aggregate numbers are saved
(no job titles or companies).
"""

from __future__ import annotations

import json
import sys

import pandas as pd

from skillscope.config import MODELS_DIR, REPORTS_DIR
from skillscope.db.database import connect
from skillscope.etl.clean import load_clean_jobs
from skillscope.etl.skill_extractor import EXCLUDED_SKILLS
from skillscope.etl.skills import canonicalize_skill_text
from skillscope.ml.drift import MIN_CLASS_N, compare_skill_shares, evaluate_with_ci
from skillscope.ml.labels import to_family
from skillscope.ml.pipeline import build_pipeline, make_classifier
from skillscope.ml.predict import load_model
from skillscope.ml.split import time_split
from skillscope.ml.tracks import TRACKS, make_labels
from skillscope.ml.weak_labels import RULES_VERSION, weak_label

VALIDATION_JSON = REPORTS_DIR / "weak_label_validation.json"
REPORT_PATH = REPORTS_DIR / "drift_report.txt"
RESULTS_PATH = REPORTS_DIR / "drift_results.json"
DEPLOYED = "deployed"
TWIN = "text-only twin"

# Skills our live extractor skips on purpose (or finds more strictly than the 2023 pipeline):
# their live share is 0% or too low by construction, so comparing them would be misleading.
NOT_COMPARABLE = sorted(EXCLUDED_SKILLS | {"r"})
_lines: list[str] = []


def out(text: str = "") -> None:
    """Print a line AND keep it for the report file."""
    print(text)
    _lines.append(text)


def section(title: str) -> None:
    out()
    out("=" * 70)
    out(title)
    out("=" * 70)


def load_reliable_families() -> list[str]:
    """Families whose rules agreed with the dataset at the pre-set precision threshold."""
    if not VALIDATION_JSON.exists():
        raise SystemExit("Run first: python scripts/validate_weak_labels.py")
    info = json.loads(VALIDATION_JSON.read_text(encoding="utf-8"))
    if info.get("rules_version") != RULES_VERSION:
        raise SystemExit(
            f"{VALIDATION_JSON.name} was made with rules {info.get('rules_version')}, "
            f"but the code has {RULES_VERSION}. Re-run scripts/validate_weak_labels.py."
        )
    return list(info["reliable"])


def rule_labels(titles: pd.Series) -> pd.Series:
    """Weak label per title (each distinct title is labelled once)."""
    lookup = {title: weak_label(title) for title in titles.unique()}
    return titles.map(lookup)


def live_model_frame(live: pd.DataFrame) -> pd.DataFrame:
    """Live rows in the column layout the Pipeline expects. Live data has no schedule type."""
    return pd.DataFrame(
        {
            "job_title": live["title"].to_numpy(),
            "skills": live["skills"].to_numpy(),
            "job_schedule_type": None,
            "job_work_from_home": live["remote"].astype(bool).to_numpy(),
        }
    )


def fmt(value: float, interval: list[float]) -> str:
    return f"{value:.3f} [{interval[0]:.3f}-{interval[1]:.3f}]"


def describe(table: pd.DataFrame) -> str:
    return ", ".join(
        f"{skill} ({row.ref_share * 100:.0f}%->{row.cur_share * 100:.0f}%)"
        for skill, row in table.iterrows()
    ) or "-"


def main() -> int:
    reliable = load_reliable_families()
    track = TRACKS["skills_only"]

    clean = load_clean_jobs().query("has_skills")
    train, test = time_split(clean)
    train = train.assign(rule=rule_labels(train["job_title"]))
    test = test.assign(
        truth=to_family(test["job_title_short"]), rule=rule_labels(test["job_title"])
    )

    with connect() as conn:
        live_all = pd.read_sql_query(
            "SELECT source, title, remote, skills, n_skills FROM jobs", conn
        )
    if live_all.empty:
        raise SystemExit("No live jobs. Run: python scripts/sync_jobs.py")
    live_all["skills"] = live_all["skills"].fillna("")
    live = live_all[live_all["n_skills"] > 0].copy()
    live["rule"] = rule_labels(live["title"])

    section(f"0. SETUP (weak-label rules {RULES_VERSION}, frozen)")
    out("Evaluated families (rules met the precision threshold): " + ", ".join(reliable))
    out("Families not in this list were unvalidated in validate_weak_labels.py and are left out.")
    out(f"Live jobs in database: {len(live_all):,} "
        f"(with >= 1 recognised skill: {len(live):,}, {len(live) / len(live_all) * 100:.0f}%)")
    out(f"2023 training rows with skills: {len(train):,}")

    section("1. SCOPE: how many titles fall into our role families?")
    out(f"2023 training period: {train['rule'].notna().mean() * 100:.1f}% of titles match a rule")
    live_scope = rule_labels(live_all["title"]).notna().mean() * 100
    out(f"Live listings:        {live_scope:.1f}% of titles match a rule")
    out("The live job board is a general board, so most postings are outside the 7 families.")

    # ---- models ------------------------------------------------------------------------
    deployed = load_model("skills_only")
    best = json.loads((MODELS_DIR / "best_params_skills_only.json").read_text(encoding="utf-8"))
    print("\nTraining the text-only twin on the 2023 training period (about 1-2 minutes)...")
    twin = build_pipeline("skills", make_classifier(best["model"], best["params"]))
    twin.fit(train, make_labels(train["job_title_short"], track.label_mode))
    models = {DEPLOYED: deployed, TWIN: twin}

    # ---- settings A, B, C ----------------------------------------------------------------
    a = test[test["truth"].isin(reliable)]
    b = test[test["rule"].isin(reliable)]
    c = live[live["rule"].isin(reliable)]
    if c.empty:
        raise SystemExit("No live rows with a reliable weak label.")
    settings = {
        "A": ("2023 test (Oct-Dec), dataset labels", a["truth"].tolist(), a),
        "B": ("2023 test (Oct-Dec), rule labels", b["rule"].tolist(), b),
        "C": ("LIVE 2026, rule labels", c["rule"].tolist(), live_model_frame(c)),
    }

    results: dict = {}
    for key, (description, y_true, X) in settings.items():
        results[key] = {"description": description}
        for model_name, model in models.items():
            predictions = model.predict(X).tolist()
            results[key][model_name] = evaluate_with_ci(y_true, predictions, reliable)

    section("2. SCORES (95% bootstrap interval in brackets)")
    rows = []
    for key in settings:
        for model_name in models:
            r = results[key][model_name]
            rows.append({
                "set": key,
                "model": model_name,
                "rows": f"{r['n']:,}",
                "accuracy": fmt(r["accuracy"], r["accuracy_ci"]),
                "macro_F1": fmt(r["macro_f1"], r["macro_f1_ci"]),
            })
    out(pd.DataFrame(rows).to_string(index=False))
    for key, (description, _y, _X) in settings.items():
        out(f"  {key} = {description}")
    out("Live rows in C by source: "
        + ", ".join(f"{name}: {count}" for name, count in c["source"].value_counts().items()))
    out("Macro-F1 is the main metric. Accuracy is dominated by the biggest family in each set.")
    out("The three sets contain different mixes of families, so their scores are not directly comparable.")

    section(f"3. RECALL PER FAMILY (deployed model; shown only when n >= {MIN_CLASS_N})")
    recall_rows = []
    for family in reliable:
        row = {"family": family}
        for key in settings:
            stats = results[key][DEPLOYED]["per_class"][family]
            row[f"{key}_n"] = stats["support"]
            row[f"{key}_recall"] = (
                f"{stats['recall']:.2f}" if stats["support"] >= MIN_CLASS_N else "too few"
            )
        recall_rows.append(row)
    out(pd.DataFrame(recall_rows).to_string(index=False))

    section("4. HOW TO READ THIS")
    out("A -> B: label definition (dataset labels vs our rules); only clear titles are kept.")
    out("B -> C: time (2023 -> 2026) + source (Google-scraped world data vs one European board)")
    out("        + skill extraction (dataset pipeline vs our keyword matching).")
    out("        We cannot separate these three.")
    out("Deployed vs twin: if both behave alike, the metadata mismatch (no schedule type,")
    out("fewer skills per posting) is not what drives the change.")
    out("Rule labels are approximate (2.5-9% disagreement with the dataset on reliable families).")

    # ---- label-free data drift ------------------------------------------------------------
    section("5. DATA DRIFT: how often is each skill listed? (2023 Jan-Sep vs live, same rule family)")
    out(f"Mean skills per posting (postings with >= 1 skill): 2023 {train['n_skills'].mean():.1f}, "
        f"live {live['n_skills'].mean():.1f}  (extraction methods differ)")
    out("Not compared (our live extractor skips them or is stricter than the 2023 pipeline): "
        + ", ".join(NOT_COMPARABLE))
    out("Alias spellings are merged (for example 'powerbi' -> 'power bi').")
    out("Our extraction finds fewer skills per posting, which pushes every live share down:")
    out("so 'listed MORE often' is stronger evidence than 'listed LESS often'.")
    drift: dict = {}
    for family in reliable:
        ref = train.loc[train["rule"] == family, "skills"].map(canonicalize_skill_text)
        cur = live.loc[live["rule"] == family, "skills"].map(canonicalize_skill_text)
        if len(cur) < MIN_CLASS_N:
            out(f"\n{family}: only {len(cur)} live postings -> too few to compare")
            continue
        table = compare_skill_shares(ref, cur)
        table = table.drop(index=[s for s in NOT_COMPARABLE if s in table.index])
        main_skills = table[(table["ref_share"] >= 0.05) | (table["cur_share"] >= 0.05)]
        mean_psi = float(main_skills["psi"].mean()) if len(main_skills) else 0.0
        up = table[table["change"] > 0].head(6)
        down = table[table["change"] < 0].tail(6).iloc[::-1]
        out(f"\n{family}: 2023 n={len(ref):,}, live n={len(cur):,}, "
            f"mean PSI over main skills = {mean_psi:.3f}")
        out("  Listed MORE often now: " + describe(up))
        out("  Listed LESS often now: " + describe(down))
        drift[family] = {
            "n_ref": int(len(ref)),
            "n_live": int(len(cur)),
            "mean_psi": round(mean_psi, 4),
            "up": up.reset_index().round(4).to_dict("records"),
            "down": down.reset_index().round(4).to_dict("records"),
        }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(_lines), encoding="utf-8")
    RESULTS_PATH.write_text(
        json.dumps(
            {
                "rules_version": RULES_VERSION,
                "reliable_families": reliable,
                "min_class_n": MIN_CLASS_N,
                "not_comparable_skills": NOT_COMPARABLE,
                "live_jobs": int(len(live_all)),
                "live_jobs_with_skills": int(len(live)),
                "settings": results,
                "data_drift": drift,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nSaved: {REPORT_PATH.name} and {RESULTS_PATH.name} in {REPORTS_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())