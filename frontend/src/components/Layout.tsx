import { NavLink, Outlet } from "react-router-dom";

import { useAuthStatus, useInvalidateData, useLatestSync, useTriggerSync } from "../api/hooks";
import { relativeTime } from "../lib/format";
import { useEffect, useRef } from "react";

function SyncPanel() {
  const { data: run } = useLatestSync();
  const trigger = useTriggerSync();
  const invalidateData = useInvalidateData();
  const wasRunning = useRef(false);

  useEffect(() => {
    if (wasRunning.current && run && run.status !== "running") {
      invalidateData();
    }
    wasRunning.current = run?.status === "running";
  }, [run?.status]);

  const running = run?.status === "running" || trigger.isPending;

  return (
    <div className="sync-panel">
      <button className="btn btn-primary btn-block" onClick={() => trigger.mutate()} disabled={running}>
        {running ? "Syncing…" : "Sync now"}
      </button>
      <p className="sync-status">
        {run == null && "Never synced — run your first sync."}
        {run?.status === "success" && `Synced ${relativeTime(run.finished_at)}`}
        {run?.status === "error" && (
          <span className="text-danger" title={run.error ?? undefined}>
            Last sync failed
          </span>
        )}
        {run?.status === "running" && "Pulling data from Upwork…"}
      </p>
      {trigger.isError && <p className="sync-status text-danger">{trigger.error.message}</p>}
    </div>
  );
}

export function Layout() {
  const { data: auth } = useAuthStatus();
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark" aria-hidden>
            ◉
          </span>
          <span className="brand-name">Upwork Radar</span>
          {auth && <span className={`mode-badge mode-${auth.mode}`}>{auth.mode === "mock" ? "Mock data" : "Live API"}</span>}
        </div>
        <nav>
          <NavLink to="/" end>
            Jobs
          </NavLink>
          <NavLink to="/profile">Profile</NavLink>
          <NavLink to="/contracts">Contracts</NavLink>
          <NavLink to="/settings">Settings</NavLink>
        </nav>
        <SyncPanel />
      </aside>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
