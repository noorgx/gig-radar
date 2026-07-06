import type { RuleResult } from "../api/types";
import { matchedCount, scoreStatus } from "../lib/format";

export function ScoreChip({ score, breakdown, large }: { score: number; breakdown: RuleResult[]; large?: boolean }) {
  const status = scoreStatus(score, breakdown);
  return (
    <div className={`score-chip score-${status} ${large ? "score-large" : ""}`}>
      <span className="score-value">{score}</span>
      <span className="score-rules">{matchedCount(breakdown)} rules</span>
    </div>
  );
}
