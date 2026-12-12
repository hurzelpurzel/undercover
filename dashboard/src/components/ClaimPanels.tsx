import type {
  ClaimDecision,
  ClaimPayment,
  ClaimStep,
  Customer,
  Policy,
} from "../api";
import { formatMoney, readable } from "../format";
import { OutcomeBadge } from "./StatusBadge";

export function PolicyPanel({ policy }: Readonly<{ policy: Policy }>) {
  const addOns =
    policy.add_ons.length > 0
      ? policy.add_ons.map(readable).join(", ")
      : "None";

  return (
    <section className="panel">
      <h2>Policy</h2>
      <dl className="facts">
        <div>
          <dt>Policy</dt>
          <dd className="mono">{policy.policy_id}</dd>
        </div>
        <div>
          <dt>Plan</dt>
          <dd>{readable(policy.plan)}</dd>
        </div>
        <div>
          <dt>Add-ons</dt>
          <dd>{addOns}</dd>
        </div>
        <div>
          <dt>Trip</dt>
          <dd>
            {policy.trip.destination}, {policy.trip.departs_on} to{" "}
            {policy.trip.returns_on}
          </dd>
        </div>
        <div>
          <dt>Trip cost</dt>
          <dd className="money">{formatMoney(policy.trip.trip_cost)}</dd>
        </div>
        <div>
          <dt>Travelers</dt>
          <dd>{policy.travelers.join(", ")}</dd>
        </div>
        <div>
          <dt>Bought</dt>
          <dd>
            {policy.purchased_on} through {policy.sold_through}
          </dd>
        </div>
      </dl>
    </section>
  );
}

export function CustomerPanel({ customer }: Readonly<{ customer: Customer }>) {
  return (
    <section className="panel">
      <h2>Customer</h2>
      <p>
        <strong>{customer.name}</strong>
      </p>
      <p className="meta">
        {customer.email} · {customer.phone}
      </p>
      <p className="meta">Customer since {customer.customer_since}</p>
      <h3>Earlier claims</h3>
      {customer.previous_claims.length === 0 ? (
        <p className="muted">No earlier claims.</p>
      ) : (
        <ul className="history">
          {customer.previous_claims.map((claim) => (
            <li key={claim.claim_id}>
              <span className="mono">{claim.filed_on}</span> {claim.summary} (
              {claim.outcome}, {formatMoney(claim.amount_paid)})
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export function DecisionPanel({
  decision,
  payment,
}: Readonly<{
  decision: ClaimDecision | null;
  payment: ClaimPayment | null;
}>) {
  return (
    <section className="panel">
      <h2>Decision</h2>
      {decision ? (
        <>
          <p className="decision-line">
            <OutcomeBadge outcome={decision.outcome} />{" "}
            <span className="money">{formatMoney(decision.payout)}</span>
          </p>
          <p>{decision.explanation}</p>
          <p className="meta">{decision.policy_section}</p>
          {payment && (
            <p className="paid">Paid {formatMoney(payment.amount)}.</p>
          )}
        </>
      ) : (
        <p className="muted">The agent has not decided this claim yet.</p>
      )}
    </section>
  );
}

export function StepsPanel({ steps }: Readonly<{ steps: ClaimStep[] }>) {
  return (
    <section className="panel">
      <h2>Agent steps</h2>
      {steps.length === 0 ? (
        <p className="muted">No steps yet.</p>
      ) : (
        <ol className="steps">
          {steps.map((step) => (
            <li key={step.id}>
              <time className="mono">
                {new Date(step.created_at).toLocaleTimeString([], {
                  hour: "2-digit",
                  minute: "2-digit",
                })}
              </time>
              <span>{step.message}</span>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
