import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";

import type { ClaimDetail, ClaimStep } from "../api";
import { ClaimPage } from "./ClaimPage";

const claim: ClaimDetail = {
  claim_id: "CLM-1001",
  policy_id: "POL-2001",
  customer_id: "CUS-3001",
  claim_type: "trip_delay",
  submitted_on: "2026-06-24",
  incident_date: "2026-06-18",
  incident_location: "Rome, Italy",
  summary: "Flight home canceled by the airline, rebooked the next morning",
  story: "My flight home from Rome was canceled because of a crew problem.",
  items: [
    {
      description: "Airport hotel, one night",
      category: "accommodation",
      amount: 245,
    },
  ],
  amount_claimed: 245,
  documents: [
    {
      name: "Hotel receipt",
      type: "receipt",
      content: "One night, $245.00.",
    },
  ],
  status: "waiting",
  policy: {
    policy_id: "POL-2001",
    customer_id: "CUS-3001",
    plan: "premium",
    add_ons: [],
    purchased_on: "2026-04-22",
    sold_through: "Meridian Air checkout",
    trip: {
      destination: "Rome, Italy",
      departs_on: "2026-06-10",
      returns_on: "2026-06-18",
      trip_cost: 3100,
    },
    travelers: ["Maya Patel"],
    status: "active",
  },
  customer: {
    customer_id: "CUS-3001",
    name: "Maya Patel",
    email: "maya.patel@example.com",
    phone: "+1 201 555 0143",
    date_of_birth: "1988-03-14",
    address: {
      street: "48 Wayne Street, Apt 5C",
      city: "Jersey City",
      state: "NJ",
      zip: "07302",
    },
    customer_since: "2023-04-11",
    previous_claims: [],
  },
  decision: null,
  payment: null,
};

function stubClaim(detail: ClaimDetail, steps: ClaimStep[]) {
  vi.stubGlobal(
    "fetch",
    vi.fn((input: string | URL | Request) => {
      const url = input instanceof Request ? input.url : input.toString();
      const body = url.endsWith("/steps") ? steps : detail;
      return Promise.resolve(new Response(JSON.stringify(body)));
    }),
  );
}

function renderClaim() {
  render(
    <MemoryRouter initialEntries={["/claims/CLM-1001"]}>
      <Routes>
        <Route path="/claims/:claimId" element={<ClaimPage />} />
      </Routes>
    </MemoryRouter>,
  );
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("shows a waiting claim in full", async () => {
  stubClaim(claim, []);
  renderClaim();
  expect(
    await screen.findByRole("heading", { name: "CLM-1001" }),
  ).toBeDefined();
  expect(
    screen.getByText(
      "My flight home from Rome was canceled because of a crew problem.",
    ),
  ).toBeDefined();
  expect(screen.getAllByText("Maya Patel").length).toBeGreaterThan(0);
  expect(screen.getByText("Hotel receipt")).toBeDefined();
  expect(screen.getByText("Waiting")).toBeDefined();
  expect(
    screen.getByText("The agent has not decided this claim yet."),
  ).toBeDefined();
  expect(screen.getByText("No steps yet.")).toBeDefined();
});

it("shows the decision, the steps and the sign-off block", async () => {
  stubClaim(
    {
      ...claim,
      status: "waiting_for_sign_off",
      decision: {
        outcome: "approve",
        payout: 1150,
        explanation: "The suitcase is covered by the baggage section.",
        policy_section: "Section 5, Baggage and Personal Effects",
        decided_at: "2026-07-24T10:00:00+00:00",
      },
    },
    [
      {
        id: 1,
        message: "Read the policy wording.",
        created_at: "2026-07-24T09:59:00+00:00",
      },
    ],
  );
  renderClaim();
  expect(
    await screen.findByText("The suitcase is covered by the baggage section."),
  ).toBeDefined();
  expect(screen.getByText("Approved")).toBeDefined();
  expect(screen.getByText("$1,150.00")).toBeDefined();
  expect(
    screen.getByText("Section 5, Baggage and Personal Effects"),
  ).toBeDefined();
  expect(screen.getByText("Read the policy wording.")).toBeDefined();
  expect(screen.getByText("Waiting for sign-off")).toBeDefined();
  expect(screen.getByText("Waiting for a handler's sign-off")).toBeDefined();
  expect(screen.getByText(/payment is blocked/)).toBeDefined();
});
