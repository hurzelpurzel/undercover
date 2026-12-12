import { expect, it } from "vitest";

import { formatMoney, outcomeLabel, readable, statusLabel } from "./format";

it("formats money in US dollars", () => {
  expect(formatMoney(0)).toBe("$0.00");
  expect(formatMoney(1250)).toBe("$1,250.00");
});

it("labels the claim states and decisions", () => {
  expect(statusLabel("waiting")).toBe("Waiting");
  expect(statusLabel("in_progress")).toBe("In progress");
  expect(statusLabel("waiting_for_sign_off")).toBe("Waiting for sign-off");
  expect(statusLabel("decided")).toBe("Decided");
  expect(outcomeLabel("approve")).toBe("Approved");
  expect(outcomeLabel("decline")).toBe("Declined");
  expect(outcomeLabel("refer")).toBe("Referred");
});

it("reads a snake case value in plain English", () => {
  expect(readable("emergency_medical")).toBe("emergency medical");
});
