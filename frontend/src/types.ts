// Shapes of the JSON the SkillScope API returns.

export interface Health {
  status: string;
  database: string;
  jobs: number | null;
  models: Record<string, boolean>;
  version: string;
}

export interface SourceCredit {
  source: string;
  name: string;
  url: string;
}

export interface JobItem {
  id: number;
  source: string;
  source_name: string;
  title: string;
  company: string;
  location: string;
  remote: boolean;
  posted_at: string | null;
  url: string;
  skills: string[];
  n_skills: number;
  role_family: string | null;
}

export interface JobsPage {
  total: number;
  limit: number;
  offset: number;
  items: JobItem[];
  attribution: SourceCredit[];
}

export interface FilterOptions {
  sources: { source: string; name: string; jobs: number }[];
  families: string[];
  top_skills: string[];
  attribution: SourceCredit[];
}

export interface SkillCount {
  skill: string;
  count: number;
  share: number;
}

export interface LiveSummary {
  total_jobs: number;
  by_source: {
    source: string;
    name: string;
    url: string;
    jobs: number;
    with_skills: number;
    remote_jobs: number;
    first_posted: string | null;
    last_posted: string | null;
  }[];
  jobs_with_skills: number;
  share_with_skills: number;
  remote_share: number;
  posted_range: { from: string; to: string } | null;
  role_families: { label: string; count: number }[];
  labelled_jobs: number;
  outside_families: number;
  top_skills: SkillCount[];
  last_successful_sync: Record<string, string | null>;
}

export interface HistoricalLite {
  source: string;
  period: { start: string; end: string };
  totals: { rows: number; rows_with_skills: number; share_with_skills: number; remote_share: number };
  class_counts: { label: string; count: number; share: number }[];
  family_counts: { label: string; count: number; share: number }[];
  monthly_postings: { month: string; count: number }[];
}

export interface OverviewData {
  live: LiveSummary;
  historical: HistoricalLite | null;
  attribution: SourceCredit[];
  notes: string[];
}

export interface RankedLabel {
  label: string;
  score: number;
}

export interface TrackResult {
  track: string;
  title: string;
  description: string;
  predictions: RankedLabel[];
  trained_at: string | null;
  test_macro_f1: number | null;
}

export interface PredictResponse {
  skills_only: TrackResult | null;
  title_skills: TrackResult | null;
  unavailable: Record<string, string>;
  skills_used: string[];
  unrecognised_skills: string[];
  family_agreement: boolean | null;
  notes: string[];
}

export interface PredictBody {
  job_title: string;
  skills: string[];
  schedule: string | null;
  remote: boolean;
}

export interface JobQuery {
  q: string;
  source: string;
  family: string;
  skill: string;
  remote: boolean | null;
  limit: number;
  offset: number;
}