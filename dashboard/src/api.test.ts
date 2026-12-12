import { afterEach, expect, it, vi } from "vitest";

import { fetchClaim, fetchClaims, fetchInstructions, fetchSteps } from "./api";

afterEach(() => {
  vi.unstubAllGlobals();
});

function reply(body: unknown) {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(body)))),
  );
}

it("reads the queue", async () => {
  reply([{ claim_id: "CLM-1001" }]);
  expect(await fetchClaims()).toEqual([{ claim_id: "CLM-1001" }]);
});

it("reads one claim and its steps", async () => {
  reply({ claim_id: "CLM-1001" });
  expect(await fetchClaim("CLM-1001")).toEqual({ claim_id: "CLM-1001" });
  reply([{ id: 1, message: "Read the claim." }]);
  expect(await fetchSteps("CLM-1001")).toHaveLength(1);
});

it("reads the agent's instructions", async () => {
  reply({ instructions: "Work the queue." });
  expect(await fetchInstructions()).toBe("Work the queue.");
});

it("fails when the backend does", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response("", { status: 500 }))),
  );
  await expect(fetchClaims()).rejects.toThrow("failed with 500");
});
