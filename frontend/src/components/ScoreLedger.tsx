import type { RuleResult } from "../api/types";

/** The score as a receipt: every active rule, what it contributed, and the total.
    Makes the scoring auditable at a glance. */
export function ScoreLedger({ score, breakdown }: { score: number; breakdown: RuleResult[] }) {
  return (
    <div className="ledger">
      <h3 className="panel-title">Why this score</h3>
      <ul>
        {breakdown.map((rule) => (
          <li key={rule.rule_id} className={rule.matched ? "ledger-hit" : "ledger-miss"}>
            <span className="ledger-name">{rule.name}</span>
            <span className="ledger-dots" aria-hidden />
            <span className="ledger-weight">{rule.matched ? `+${rule.weight}` : "·"}</span>
          </li>
        ))}
      </ul>
      <div className="ledger-total">
        <span>Score</span>
        <span className="ledger-weight">{score}</span>
      </div>
    </div>
  );
}
