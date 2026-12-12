import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import {
  fetchClaim,
  fetchSteps,
  type ClaimDetail,
  type ClaimStep,
} from "../api";
import {
  CustomerPanel,
  DecisionPanel,
  PolicyPanel,
  StepsPanel,
} from "../components/ClaimPanels";
import { StatusBadge } from "../components/StatusBadge";
import { formatMoney, readable } from "../format";

export function ClaimPage() {
  const { claimId } = useParams();
  const [claim, setClaim] = useState<ClaimDetail | null>(null);
  const [steps, setSteps] = useState<ClaimStep[]>([]);

  useEffect(() => {
    if (!claimId) {
      return;
    }
    const id = claimId;
    let active = true;

    async function load() {
      const [detail, claimSteps] = await Promise.all([
        fetchClaim(id),
        fetchSteps(id),
      ]);
      if (active) {
        setClaim(detail);
        setSteps(claimSteps);
      }
    }

    void load();
    const timer = setInterval(() => void load(), 1500);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [claimId]);

  if (!claimId) {
    return <p>No claim selected.</p>;
  }

  if (!claim) {
    return <p>Loading claim {claimId}...</p>;
  }

  return (
    <article>
      <Link to="/" className="back">
        Back to the queue
      </Link>
      <header className="claim-header">
        <div>
          <p className="eyebrow">Claim</p>
          <h1 className="mono">{claim.claim_id}</h1>
          <p className="lede">{claim.summary}</p>
        </div>
        <StatusBadge status={claim.status} />
      </header>
      <p className="meta">
        {claim.customer.name} · {readable(claim.claim_type)} ·{" "}
        {claim.incident_date} · {claim.incident_location} · submitted{" "}
        {claim.submitted_on}
      </p>
      {claim.status === "waiting_for_sign_off" && (
        <aside className="notice notice--alert">
          <strong>Waiting for a handler's sign-off</strong>
          <p>
            The payout is over $1,000, so the payment is blocked until a handler
            signs it off.
          </p>
        </aside>
      )}
      <div className="claim-grid">
        <div className="stack">
          <section className="panel">
            <h2>The claim</h2>
            <p>{claim.story}</p>
          </section>
          <section className="panel">
            <h2>Items claimed</h2>
            <table className="items" aria-label="Items claimed">
              <thead>
                <tr>
                  <th>Item</th>
                  <th>Category</th>
                  <th className="right">Amount</th>
                </tr>
              </thead>
              <tbody>
                {claim.items.map((item, index) => (
                  <tr key={`${item.description}-${index.toString()}`}>
                    <td>{item.description}</td>
                    <td>{readable(item.category)}</td>
                    <td className="right money">{formatMoney(item.amount)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="total">
              Amount claimed{" "}
              <span className="money">{formatMoney(claim.amount_claimed)}</span>
            </p>
          </section>
          <section className="panel">
            <h2>Documents</h2>
            <div className="documents">
              {claim.documents.map((document) => (
                <article key={document.name} className="document">
                  <h3>{document.name}</h3>
                  <p className="meta">{readable(document.type)}</p>
                  <p>{document.content}</p>
                </article>
              ))}
            </div>
          </section>
        </div>
        <aside className="stack">
          <DecisionPanel decision={claim.decision} payment={claim.payment} />
          <StepsPanel steps={steps} />
          <PolicyPanel policy={claim.policy} />
          <CustomerPanel customer={claim.customer} />
        </aside>
      </div>
    </article>
  );
}
