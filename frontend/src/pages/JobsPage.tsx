import { useState } from "react";
import { Link } from "react-router-dom";

import { useJobs } from "../api/hooks";
import type { Job } from "../api/types";
import { ScoreChip } from "../components/ScoreChip";
import { money, rateLine, relativeTime, scoreStatus } from "../lib/format";

function ClientCell({ job }: { job: Job }) {
  const client = job.client;
  if (!client) return <div className="client-cell muted">no client data</div>;
  return (
    <div className="client-cell">
      <span>{client.country ?? "Unknown"}</span>
      <span className="mono">{money(client.total_spent)} spent</span>
      <span className="mono">
        {client.avg_rating != null ? `★ ${client.avg_rating.toFixed(1)}` : "no rating"} ·{" "}
        {client.total_hires ?? 0} hires
      </span>
      {client.payment_verified ? (
        <span className="verified">✓ payment verified</span>
      ) : (
        <span className="unverified">unverified</span>
      )}
    </div>
  );
}

function JobRow({ job }: { job: Job }) {
  return (
    <Link to={`/jobs/${encodeURIComponent(job.id)}`} className="job-row">
      <ScoreChip score={job.score} breakdown={job.breakdown} />
      <div className="job-main">
        <h2>{job.title}</h2>
        <p className="job-meta mono">
          {job.job_type ?? "?"} · {rateLine(job)} · {job.experience_level ?? "any level"} ·{" "}
          {job.proposals_count != null ? `${job.proposals_count} proposals` : "proposals n/a"} ·{" "}
          {relativeTime(job.posted_at)}
        </p>
        <p className="job-snippet">{job.description}</p>
        {job.skills.length > 0 && (
          <div className="chips">
            {job.skills.slice(0, 6).map((skill) => (
              <span key={skill} className="chip">
                {skill}
              </span>
            ))}
          </div>
        )}
      </div>
      <ClientCell job={job} />
    </Link>
  );
}

export function JobsPage() {
  const [q, setQ] = useState("");
  const [jobType, setJobType] = useState("");
  const [minScore, setMinScore] = useState("");
  const [sort, setSort] = useState<"score" | "posted_at">("score");

  const { data, isLoading, isError, error } = useJobs({
    q: q || undefined,
    job_type: jobType || undefined,
    min_score: minScore ? Number(minScore) : undefined,
    sort,
  });

  const strong = data?.items.filter((job) => scoreStatus(job.score, job.breakdown) === "strong").length ?? 0;

  return (
    <>
      <header className="page-head">
        <h1>Jobs</h1>
        {data && (
          <p className="page-sub">
            <span className="mono">{data.total}</span> saved jobs ·{" "}
            <span className="mono strong-count">{strong}</span> strong signals
          </p>
        )}
      </header>

      <div className="toolbar">
        <input
          type="search"
          placeholder="Search title or description"
          value={q}
          onChange={(event) => setQ(event.target.value)}
          aria-label="Search jobs"
        />
        <select value={jobType} onChange={(event) => setJobType(event.target.value)} aria-label="Job type">
          <option value="">All types</option>
          <option value="hourly">Hourly</option>
          <option value="fixed">Fixed price</option>
        </select>
        <input
          type="number"
          placeholder="Min score"
          value={minScore}
          onChange={(event) => setMinScore(event.target.value)}
          aria-label="Minimum score"
          className="input-narrow"
        />
        <select
          value={sort}
          onChange={(event) => setSort(event.target.value as "score" | "posted_at")}
          aria-label="Sort by"
        >
          <option value="score">Best score first</option>
          <option value="posted_at">Newest first</option>
        </select>
      </div>

      {isLoading && <p className="muted">Loading jobs…</p>}
      {isError && <p className="text-danger">Could not load jobs: {error.message}</p>}
      {data && data.items.length === 0 && (
        <div className="empty">
          <p>No jobs stored yet.</p>
          <p className="muted">Run "Sync now" in the sidebar to pull jobs for your saved searches.</p>
        </div>
      )}
      <div className="job-list">{data?.items.map((job) => <JobRow key={job.id} job={job} />)}</div>
    </>
  );
}
