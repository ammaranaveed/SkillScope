"""Create EDA figures from the cleaned dataset.

Run from the project root:  python scripts/make_eda_plots.py

Generates three PNG figures: job category distribution,
top 20 skills, and a skill-demand heatmap by job category.
All figures are saved at 150 DPI without opening plot windows.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to files only, no pop-up windows
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from skillscope.config import FIGURES_DIR  # noqa: E402
from skillscope.etl.clean import SKILL_SEPARATOR, load_clean_jobs  # noqa: E402


def plot_class_distribution(df: pd.DataFrame, path: Path) -> None:
    counts = df["job_title_short"].value_counts().sort_values()
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(list(counts.index), counts.values)
    ax.set_title("Job postings per category (2023)")
    ax.set_xlabel("Number of postings")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_top_skills(skill_rows: pd.DataFrame, path: Path) -> None:
    top = skill_rows["skill"].value_counts().head(20).sort_values()
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh(list(top.index), top.values)
    ax.set_title("Top 20 most demanded skills")
    ax.set_xlabel("Number of postings that list the skill")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_skill_heatmap(modelling: pd.DataFrame, skill_rows: pd.DataFrame, path: Path) -> None:
    """For each class: what % of its postings list each of the top 12 skills?"""
    counts = skill_rows.groupby(["job_title_short", "skill"]).size().unstack(fill_value=0)
    class_sizes = modelling["job_title_short"].value_counts().reindex(counts.index)
    share = counts.div(class_sizes, axis=0) * 100

    top_skills = skill_rows["skill"].value_counts().head(12).index
    class_order = modelling["job_title_short"].value_counts().index
    share = share.loc[class_order, top_skills]

    fig, ax = plt.subplots(figsize=(11, 6))
    image = ax.imshow(share.values, aspect="auto", cmap="viridis")
    ax.set_xticks(range(share.shape[1]))
    ax.set_xticklabels(list(share.columns), rotation=45, ha="right")
    ax.set_yticks(range(share.shape[0]))
    ax.set_yticklabels(list(share.index))
    for i in range(share.shape[0]):
        for j in range(share.shape[1]):
            value = share.values[i, j]
            ax.text(j, i, f"{value:.0f}", ha="center", va="center",
                    color="black" if value > 60 else "white", fontsize=8)
    ax.set_title("Skill demand by job category (% of the category's postings)")
    fig.colorbar(image, ax=ax, label="% of postings listing the skill")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> int:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    df = load_clean_jobs()
    modelling = df[df["has_skills"]]

    # One row per (posting, skill) pair: easy to count and group.
    skill_rows = modelling[["job_title_short", "skills"]].copy()
    skill_rows["skill"] = skill_rows["skills"].str.split(SKILL_SEPARATOR)
    skill_rows = skill_rows.explode("skill")

    plot_class_distribution(df, FIGURES_DIR / "class_distribution.png")
    plot_top_skills(skill_rows, FIGURES_DIR / "top_skills.png")
    plot_skill_heatmap(modelling, skill_rows, FIGURES_DIR / "skill_heatmap_by_class.png")
    print(f"Figures saved in: {FIGURES_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
