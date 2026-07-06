import type { Job, RuleResult } from "../api/types";

export function money(value: number | null | undefined, currency = "USD"): string {
  if (value === null || value === undefined) return "—";
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    maximumFractionDigits: value >= 1000 ? 0 : 2,
  }).format(value);
}

export function relativeTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const then = new Date(iso).getTime();
  const minutes = Math.round((Date.now() - then) / 60_000);
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.round(hours / 24);
  if (days < 30) return `${days}d ago`;
  return new Date(iso).toLocaleDateString();
}

export function shortDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" });
}

export function rateLine(job: Job): string {
  if (job.job_type === "hourly") {
    const min = job.hourly_min != null ? `$${job.hourly_min}` : "?";
    const max = job.hourly_max != null ? `$${job.hourly_max}` : "?";
    return `${min}–${max}/hr`;
  }
  if (job.budget != null) return `${money(job.budget, job.currency ?? "USD")} fixed`;
  return "budget n/a";
}

export type ScoreStatus = "strong" | "mid" | "low";

/** Status is relative to the max achievable score under current rules — never hardcoded to specific weights. */
export function scoreStatus(score: number, breakdown: RuleResult[]): ScoreStatus {
  const maxPossible = breakdown.reduce((sum, rule) => sum + Math.max(0, rule.weight), 0);
  if (maxPossible <= 0) return "low";
  const ratio = score / maxPossible;
  if (ratio >= 0.6) return "strong";
  if (ratio >= 0.35) return "mid";
  return "low";
}

export function matchedCount(breakdown: RuleResult[]): string {
  return `${breakdown.filter((rule) => rule.matched).length}/${breakdown.length}`;
}
