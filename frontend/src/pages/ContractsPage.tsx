import { useContracts } from "../api/hooks";
import { money, shortDate } from "../lib/format";

export function ContractsPage() {
  const { data: contracts, isLoading, isError, error } = useContracts();

  if (isLoading) return <p className="muted">Loading contracts…</p>;
  if (isError) return <p className="text-danger">Could not load contracts: {error.message}</p>;

  const active = contracts?.filter((contract) => contract.status === "active").length ?? 0;
  const totalCharged = contracts?.reduce((sum, contract) => sum + (contract.total_charged ?? 0), 0) ?? 0;

  return (
    <>
      <header className="page-head">
        <h1>Contracts</h1>
        {contracts && contracts.length > 0 && (
          <p className="page-sub">
            <span className="mono">{contracts.length}</span> contracts ·{" "}
            <span className="mono">{active}</span> active · <span className="mono">{money(totalCharged)}</span>{" "}
            charged all-time
          </p>
        )}
      </header>

      {contracts && contracts.length === 0 && (
        <div className="empty">
          <p>No contracts stored yet.</p>
          <p className="muted">Run "Sync now" in the sidebar to pull your contracts.</p>
        </div>
      )}

      {contracts && contracts.length > 0 && (
        <div className="table-wrap panel">
          <table>
            <thead>
              <tr>
                <th>Contract</th>
                <th>Client</th>
                <th>Type</th>
                <th>Rate / budget</th>
                <th>Status</th>
                <th>Started</th>
                <th>Ended</th>
                <th className="num">Charged</th>
              </tr>
            </thead>
            <tbody>
              {contracts.map((contract) => (
                <tr key={contract.id}>
                  <td>{contract.title ?? "—"}</td>
                  <td>{contract.client_name ?? "—"}</td>
                  <td>{contract.contract_type ?? "—"}</td>
                  <td className="mono">
                    {contract.contract_type === "hourly"
                      ? contract.rate != null
                        ? `$${contract.rate}/hr`
                        : "—"
                      : money(contract.budget)}
                  </td>
                  <td>
                    <span className={`status status-${contract.status ?? "unknown"}`}>{contract.status ?? "?"}</span>
                  </td>
                  <td className="mono">{shortDate(contract.started_at)}</td>
                  <td className="mono">{shortDate(contract.ended_at)}</td>
                  <td className="mono num">{money(contract.total_charged)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
