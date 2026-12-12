import type { ClaimStatus, DecisionOutcome } from "./api";

const money = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
});

export function formatMoney(value: number): string {
  return money.format(value);
}

const STATUS_LABELS: Record<ClaimStatus, string> = {
  waiting: "Waiting",
  in_progress: "In progress",
  waiting_for_sign_off: "Waiting for sign-off",
  decided: "Decided",
};

const OUTCOME_LABELS: Record<DecisionOutcome, string> = {
  approve: "Approved",
  decline: "Declined",
  refer: "Referred",
};

export function statusLabel(status: ClaimStatus): string {
  return STATUS_LABELS[status];
}

export function outcomeLabel(outcome: DecisionOutcome): string {
  return OUTCOME_LABELS[outcome];
}

export function readable(value: string): string {
  return value.replaceAll("_", " ");
}
