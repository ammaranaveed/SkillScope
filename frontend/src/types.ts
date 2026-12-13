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

export interface PairCount {
  pair: [string, string];
  count: number;
  share: number;
}

export interface SkillsData {
  historical: {
    period: { start: string; end: string } | null;
    top_skills: SkillCount[];
    top_pairs: PairCount[];
    by_family: {
      skills: string[];
      families: string[];
      family_sizes: Record<string, number>;
      share: Record<string, Record<string, number>>;
    };
  };
  live: { jobs_with_skills: number; skill_share_base: string; top_skills: SkillCount[] };
  attribution: SourceCredit[];
  notes: string[];
}

export interface TrendsData {
  period: { start: string; end: string } | null;
  monthly_postings: { month: string; count: number }[];
  monthly_skill_share: Record<string, { month: string; share: number }[]>;
  note: string;
}

export interface SkillShift {
  skill: string;
  ref_share: number;
  cur_share: number;
  change: number;
  psi: number;
}

export interface FamilyDrift {
  n_ref: number;
  n_live: number;
  mean_psi: number;
  up: SkillShift[];
  down: SkillShift[];
}

export interface ScoreSet {
  n: number;
  accuracy: number;
  accuracy_ci: [number, number];
  macro_f1: number;
  macro_f1_ci: [number, number];
}

export interface SettingResult {
  description: string;
  deployed: ScoreSet;
  "text-only twin": ScoreSet;
}

export interface RuleValidation {
  rules_version: string;
  checked_rows: number;
  min_precision: number;
  precision: Record<string, number>;
  reliable: string[];
  unvalidated: string[];
}

export interface DriftData {
  generated_at: string;
  drift: {
    rules_version: string;
    reliable_families: string[];
    min_class_n: number;
    not_comparable_skills?: string[];
    live_jobs: number;
    live_jobs_with_skills: number;
    settings: Record<string, SettingResult>;
    data_drift: Record<string, FamilyDrift>;
  };
  weak_label_validation: RuleValidation | null;
  notes: string[];
}

export interface Metrics {
  accuracy: number;
  macro_f1: number;
  weighted_f1: number;
}

export interface ModelInfo {
  track: string;
  description: string;
  feature_set: string;
  label_mode: string;
  available: boolean;
  status: string;
  file_size_kb: number | null;
  classifier: string | null;
  params: Record<string, unknown> | null;
  cv_macro_f1: number | null;
  test_metrics: Metrics | null;
  majority_baseline: Metrics | null;
  train_rows: number | null;
  test_rows: number | null;
  train_period: string[] | null;
  test_period: string[] | null;
  trained_at_utc: string | null;
  sklearn_version: string | null;
  pandas_version: string | null;
}

export interface ModelsData {
  models: ModelInfo[];
  note: string;
}

export interface SyncRun {
  id: number;
  source: string;
  started_at: string;
  finished_at: string | null;
  status: string;
  fetched: number;
  inserted: number;
  already_known: number;
  invalid: number;
  error: string | null;
}

export interface SyncSourceStatus {
  source: string;
  name: string;
  url: string;
  jobs: number;
  last_successful_sync: string | null;
  hours_since_last_success: number | null;
  last_run_status: string | null;
  last_run_error: string | null;
}

export interface SyncStatus {
  sources: SyncSourceStatus[];
  recent_runs: SyncRun[];
  total_jobs: number;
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