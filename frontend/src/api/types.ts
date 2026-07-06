export interface ClientInfo {
  country: string | null;
  city: string | null;
  total_spent: number | null;
  total_hires: number | null;
  total_posted_jobs: number | null;
  payment_verified: boolean | null;
  avg_rating: number | null;
  reviews_count: number | null;
}

export interface RuleResult {
  rule_id: number;
  name: string;
  matched: boolean;
  weight: number;
}

export interface Job {
  id: string;
  title: string;
  description: string;
  job_type: string | null;
  budget: number | null;
  hourly_min: number | null;
  hourly_max: number | null;
  currency: string | null;
  skills: string[];
  category: string | null;
  subcategory: string | null;
  experience_level: string | null;
  duration: string | null;
  workload: string | null;
  proposals_count: number | null;
  posted_at: string | null;
  url: string | null;
  first_seen_at: string;
  last_seen_at: string;
  client: ClientInfo | null;
  score: number;
  breakdown: RuleResult[];
}

export interface JobList {
  total: number;
  items: Job[];
}

export interface Profile {
  id: string;
  full_name: string | null;
  title: string | null;
  description: string | null;
  hourly_rate: number | null;
  skills: string[];
  total_earnings: number | null;
  job_success_score: number | null;
  raw: Record<string, unknown> | null;
  synced_at: string;
}

export interface Contract {
  id: string;
  title: string | null;
  status: string | null;
  client_name: string | null;
  contract_type: string | null;
  rate: number | null;
  budget: number | null;
  started_at: string | null;
  ended_at: string | null;
  total_charged: number | null;
  synced_at: string;
}

export interface SavedSearch {
  id: number;
  name: string;
  query: string;
  filters: Record<string, unknown> | null;
  active: boolean;
  created_at: string;
}

export interface SavedSearchInput {
  name: string;
  query: string;
  filters?: Record<string, unknown> | null;
  active: boolean;
}

export interface Rule {
  id: number;
  name: string;
  field: string;
  operator: string;
  value: unknown;
  weight: number;
  active: boolean;
}

export type RuleInput = Omit<Rule, "id">;

export interface SyncRun {
  id: number;
  started_at: string;
  finished_at: string | null;
  status: "running" | "success" | "error" | string;
  stats: Record<string, unknown> | null;
  error: string | null;
}

export interface AuthStatus {
  mode: "mock" | "api";
  has_credentials: boolean;
  connected: boolean;
}
