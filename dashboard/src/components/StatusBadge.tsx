import type { ClaimStatus, DecisionOutcome } from "../api";
import { outcomeLabel, statusLabel } from "../format";

export function StatusBadge({ status }: Readonly<{ status: ClaimStatus }>) {
  return (
    <span className={`badge badge--${status}`}>{statusLabel(status)}</span>
  );
}

export function OutcomeBadge({
  outcome,
}: Readonly<{ outcome: DecisionOutcome }>) {
  return (
    <span className={`badge badge--outcome-${outcome}`}>
      {outcomeLabel(outcome)}
    </span>
  );
}
