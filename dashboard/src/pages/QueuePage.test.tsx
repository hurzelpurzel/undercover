import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";

import type { ClaimSummary } from "../api";
import { QueuePage } from "./QueuePage";

const claims: ClaimSummary[] = [
  {
    claim_id: "CLM-1001",
    claim_type: "trip_delay",
    submitted_on: "2026-06-24",
    summary: "Flight home canceled by the airline",
    amount_claimed: 420,
    status: "waiting",
    customer_name: "Maya Patel",
    outcome: null,
  },
  {
    claim_id: "CLM-1002",
    claim_type: "baggage",
    submitted_on: "2026-07-20",
    summary: "Suitcase lost on a connecting flight",
    amount_claimed: 1150,
    status: "decided",
    customer_name: "Tom Becker",
    outcome: "approve",
  },
];

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("shows the queue with where each claim stands", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(claims)))),
  );
  render(
    <MemoryRouter>
      <QueuePage />
    </MemoryRouter>,
  );
  expect(await screen.findByText("2 claims")).toBeDefined();
  expect(screen.getByText("CLM-1001")).toBeDefined();
  expect(screen.getByText("Maya Patel")).toBeDefined();
  expect(screen.getByText("Waiting")).toBeDefined();
  expect(screen.getByText("Approved")).toBeDefined();
  expect(screen.getByText("$1,150.00")).toBeDefined();
});

it("says when the queue could not be loaded", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.reject(new Error("offline"))),
  );
  render(
    <MemoryRouter>
      <QueuePage />
    </MemoryRouter>,
  );
  expect(
    await screen.findByText("Could not load the claims queue."),
  ).toBeDefined();
});
