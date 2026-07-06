import { useProfile } from "../api/hooks";
import { money, relativeTime } from "../lib/format";

function StatTile({ label, value }: { label: string; value: string }) {
  return (
    <div className="stat-tile">
      <span className="stat-value mono">{value}</span>
      <span className="stat-label">{label}</span>
    </div>
  );
}

export function ProfilePage() {
  const { data: profile, isLoading, isError, error } = useProfile();

  if (isLoading) return <p className="muted">Loading profile…</p>;
  if (isError) return <p className="text-danger">Could not load profile: {error.message}</p>;
  if (!profile) {
    return (
      <div className="empty">
        <p>No profile stored yet.</p>
        <p className="muted">Run "Sync now" in the sidebar to pull your Upwork profile.</p>
      </div>
    );
  }

  return (
    <>
      <header className="page-head">
        <h1>{profile.full_name ?? "Profile"}</h1>
        <p className="page-sub">{profile.title}</p>
      </header>

      <div className="stat-row">
        <StatTile label="Hourly rate" value={profile.hourly_rate != null ? `$${profile.hourly_rate}/hr` : "—"} />
        <StatTile label="Total earned" value={money(profile.total_earnings)} />
        <StatTile
          label="Job success"
          value={profile.job_success_score != null ? `${profile.job_success_score}%` : "—"}
        />
        <StatTile label="Skills listed" value={String(profile.skills.length)} />
      </div>

      <article className="panel">
        <h3 className="panel-title">Overview</h3>
        <p className="job-description">{profile.description}</p>
        {profile.skills.length > 0 && (
          <div className="chips">
            {profile.skills.map((skill) => (
              <span key={skill} className="chip">
                {skill}
              </span>
            ))}
          </div>
        )}
        <p className="muted synced-note">Snapshot synced {relativeTime(profile.synced_at)}</p>
      </article>
    </>
  );
}
