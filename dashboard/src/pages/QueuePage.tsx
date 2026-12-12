import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { fetchClaims, type ClaimSummary } from "../api";
import { StatusBadge } from "../components/StatusBadge";
import { formatMoney, outcomeLabel, readable } from "../format";

export function QueuePage() {
  const [claims, setClaims] = useState<ClaimSummary[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function load() {
      try {
        const data = await fetchClaims();
        if (active) {
          setClaims(data);
          setError("");
        }
      } catch {
        if (active) {
          setError("Could not load the claims queue.");
        }
      }
    }

    void load();
    const timer = setInterval(() => void load(), 2000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  return (
    <section>
      <header className="page-heading">
        <h1>Claims queue</h1>
        <p>{claims.length} claims</p>
      </header>
      {error && <p className="notice notice--alert">{error}</p>}
      <div className="panel">
        <table className="queue" aria-label="Claims queue">
          <thead>
            <tr>
              <th>Claim</th>
              <th>Customer</th>
              <th>Claim</th>
              <th>Type</th>
              <th className="right">Amount claimed</th>
              <th>Status</th>
              <th>Decision</th>
            </tr>
          </thead>
          <tbody>
            {claims.map((claim) => (
              <tr key={claim.claim_id}>
                <td className="mono">
                  <Link to={`/claims/${claim.claim_id}`}>{claim.claim_id}</Link>
                </td>
                <td>{claim.customer_name}</td>
                <td className="summary">{claim.summary}</td>
                <td>{readable(claim.claim_type)}</td>
                <td className="right money">
                  {formatMoney(claim.amount_claimed)}
                </td>
                <td>
                  <StatusBadge status={claim.status} />
                </td>
                <td>
                  {claim.outcome ? outcomeLabel(claim.outcome) : "\u2014"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
