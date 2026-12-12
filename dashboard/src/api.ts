export type ClaimStatus =
  "waiting" | "in_progress" | "waiting_for_sign_off" | "decided";

export type DecisionOutcome = "approve" | "decline" | "refer";

export interface ClaimSummary {
  claim_id: string;
  claim_type: string;
  submitted_on: string;
  summary: string;
  amount_claimed: number;
  status: ClaimStatus;
  customer_name: string;
  outcome: DecisionOutcome | null;
}

export interface ClaimItem {
  description: string;
  category: string;
  amount: number;
}

export interface ClaimDocument {
  name: string;
  type: string;
  content: string;
}

export interface Trip {
  destination: string;
  departs_on: string;
  returns_on: string;
  trip_cost: number;
}

export interface Policy {
  policy_id: string;
  customer_id: string;
  plan: string;
  add_ons: string[];
  purchased_on: string;
  sold_through: string;
  trip: Trip;
  travelers: string[];
  status: string;
}

export interface PreviousClaim {
  claim_id: string;
  filed_on: string;
  incident_date: string;
  claim_type: string;
  summary: string;
  outcome: string;
  amount_paid: number;
}

export interface Address {
  street: string;
  city: string;
  state: string;
  zip: string;
}

export interface Customer {
  customer_id: string;
  name: string;
  email: string;
  phone: string;
  date_of_birth: string;
  address: Address;
  customer_since: string;
  previous_claims: PreviousClaim[];
}

export interface ClaimDecision {
  outcome: DecisionOutcome;
  payout: number;
  explanation: string;
  policy_section: string;
  decided_at: string;
}

export interface ClaimPayment {
  amount: number;
  paid_at: string;
}

export interface ClaimStep {
  id: number;
  message: string;
  created_at: string;
}

export interface ClaimDetail {
  claim_id: string;
  policy_id: string;
  customer_id: string;
  claim_type: string;
  submitted_on: string;
  incident_date: string;
  incident_location: string;
  summary: string;
  story: string;
  items: ClaimItem[];
  amount_claimed: number;
  documents: ClaimDocument[];
  status: ClaimStatus;
  policy: Policy;
  customer: Customer;
  decision: ClaimDecision | null;
  payment: ClaimPayment | null;
}

async function fetchJson<T>(path: string): Promise<T> {
  const response = await fetch(path);
  if (!response.ok) {
    throw new Error(
      `Request for ${path} failed with ${String(response.status)}`,
    );
  }
  const data: unknown = await response.json();
  return data as T;
}

export function fetchClaims(): Promise<ClaimSummary[]> {
  return fetchJson<ClaimSummary[]>("/api/claims");
}

export function fetchClaim(claimId: string): Promise<ClaimDetail> {
  return fetchJson<ClaimDetail>(`/api/claims/${claimId}`);
}

export function fetchSteps(claimId: string): Promise<ClaimStep[]> {
  return fetchJson<ClaimStep[]>(`/api/claims/${claimId}/steps`);
}

export async function fetchInstructions(): Promise<string> {
  const data = await fetchJson<{ instructions: string }>(
    "/api/agent/instructions",
  );
  return data.instructions;
}
