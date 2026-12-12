// One colour per role family, used everywhere so a role always looks the same.
const FAMILY_COLORS: Record<string, string> = {
  "Data Analyst": "var(--amber)",
  "Data Engineer": "var(--mint)",
  "Data Scientist": "var(--pink)",
  "Machine Learning Engineer": "var(--violet)",
  "Software Engineer": "var(--coral)",
  "Business Analyst": "var(--lime)",
  "Cloud Engineer": "var(--teal)",
};

/** Colour for a role ("Senior Data Engineer" gets the colour of "Data Engineer"). */
export function colorFor(label: string): string {
  return FAMILY_COLORS[label.replace(/^Senior\s+/, "")] ?? "var(--muted)";
}

export const SKILL_PALETTE = ["var(--coral)", "var(--amber)", "var(--mint)", "var(--pink)", "var(--violet)", "var(--teal)"];