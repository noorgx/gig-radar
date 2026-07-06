import { Link, useParams } from "react-router-dom";

import { useJob } from "../api/hooks";
import { ScoreChip } from "../components/ScoreChip";
import { ScoreLedger } from "../components/ScoreLedger";
import { money, rateLine, relativeTime, shortDate } from "../lib/format";

export function JobDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { data: job, isLoading, isError, error } = useJob(id);

  if (isLoading) return <p className="muted">Loading job…</p>;
  if (isError) return <p className="text-danger">Could not load job: {error.message}</p>;
  if (!job) return null;

  const client = job.client;

  return (
    <>
      <Link to="/" className="back-link">
        ← All jobs
      </Link>
      <header className="page-head detail-head">
        <div>
          <h1>{job.title}</h1>
          <p className="job-meta mono">
            {job.job_type ?? "?"} · {rateLine(job)} · {job.experience_level ?? "any level"} ·{" "}
            {job.proposals_count != null ? `${job.proposals_count} proposals` : "proposals n/a"} · posted{" "}
            {relativeTime(job.posted_at)}
          </p>
        </div>
        <ScoreChip score={job.score} breakdown={job.breakdown} large />
      </header>

      <div className="detail-grid">
        <article className="panel">
          <h3 className="panel-title">Description</h3>
          <p className="job-description">{job.description}</p>
          {job.skills.length > 0 && (
            <div className="chips">
              {job.skills.map((skill) => (
                <span key={skill} className="chip">
                  {skill}
                </span>
              ))}
            </div>
          )}
          <dl className="fact-list">
            <div>
              <dt>Category</dt>
              <dd>{job.category ?? "—"}{job.subcategory ? ` / ${job.subcategory}` : ""}</dd>
            </div>
            <div>
              <dt>Duration</dt>
              <dd>{job.duration ?? "—"}</dd>
            </div>
            <div>
              <dt>Workload</dt>
              <dd>{job.workload ?? "—"}</dd>
            </div>
            <div>
              <dt>First seen</dt>
              <dd>{shortDate(job.first_seen_at)}</dd>
            </div>
          </dl>
          {job.url && (
            <a className="btn btn-primary" href={job.url} target="_blank" rel="noreferrer">
              Open on Upwork ↗
            </a>
          )}
        </article>

        <aside className="detail-rail">
          <ScoreLedger score={job.score} breakdown={job.breakdown} />
          <div className="panel">
            <h3 className="panel-title">Client</h3>
            {client ? (
              <dl className="fact-list">
                <div>
                  <dt>Location</dt>
                  <dd>
                    {client.country ?? "Unknown"}
                    {client.city ? `, ${client.city}` : ""}
                  </dd>
                </div>
                <div>
                  <dt>Total spent</dt>
                  <dd className="mono">{money(client.total_spent)}</dd>
                </div>
                <div>
                  <dt>Hires</dt>
                  <dd className="mono">
                    {client.total_hires ?? "—"} of {client.total_posted_jobs ?? "—"} posted
                  </dd>
                </div>
                <div>
                  <dt>Rating</dt>
                  <dd className="mono">
                    {client.avg_rating != null ? `★ ${client.avg_rating.toFixed(2)}` : "—"} (
                    {client.reviews_count ?? 0} reviews)
                  </dd>
                </div>
                <div>
                  <dt>Payment</dt>
                  <dd>
                    {client.payment_verified ? (
                      <span className="verified">✓ verified</span>
                    ) : (
                      <span className="unverified">unverified</span>
                    )}
                  </dd>
                </div>
              </dl>
            ) : (
              <p className="muted">No client data for this job.</p>
            )}
          </div>
        </aside>
      </div>
    </>
  );
}
