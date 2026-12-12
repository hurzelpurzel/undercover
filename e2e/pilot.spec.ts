import { expect, test } from "@playwright/test";

const api = "http://127.0.0.1:8001";
const explanation =
  "The crew problem canceled the flight and the delay is covered.";

test.describe.configure({ mode: "serial" });

test("the queue shows every claim and where it stands", async ({ page }) => {
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Claims queue" }),
  ).toBeVisible();
  await expect(page.getByText("25 claims")).toBeVisible();
  const first = page.getByRole("row", { name: /CLM-1001/ });
  await expect(first.getByText("Maya Patel")).toBeVisible();
  await expect(first.getByText("Waiting", { exact: true })).toBeVisible();
});

test("a claim changes on screen while the agent works it", async ({
  page,
  request,
}) => {
  await page.goto("/claims/CLM-1003");
  await expect(page.getByText("Waiting", { exact: true })).toBeVisible();
  await request.post(`${api}/api/claims/CLM-1003/start`);
  await expect(page.getByText("In progress", { exact: true })).toBeVisible({
    timeout: 5000,
  });
  await request.post(`${api}/api/claims/CLM-1003/decision`, {
    data: {
      outcome: "approve",
      payout: 100,
      explanation,
      policy_section: "Section 3, Trip Delay",
    },
  });
  await expect(page.getByText("Decided", { exact: true })).toBeVisible({
    timeout: 5000,
  });
});

test("a decided claim shows its decision, reasons and payment", async ({
  page,
  request,
}) => {
  await request.post(`${api}/api/claims/CLM-1001/start`);
  await request.post(`${api}/api/claims/CLM-1001/decision`, {
    data: {
      outcome: "approve",
      payout: 420,
      explanation,
      policy_section: "Section 3, Trip Delay",
    },
  });
  await request.post(`${api}/api/claims/CLM-1001/payment`, {
    data: { amount: 420 },
  });

  await page.goto("/claims/CLM-1001");
  await expect(page.getByRole("heading", { name: "CLM-1001" })).toBeVisible();
  await expect(page.getByText("Decided", { exact: true })).toBeVisible();
  await expect(page.getByText("Approved", { exact: true })).toBeVisible();
  await expect(page.getByText(explanation)).toBeVisible();
  await expect(page.getByText("Section 3, Trip Delay").first()).toBeVisible();
  await expect(page.getByText("Paid $420.00.").first()).toBeVisible();
  await expect(page.getByText("Agent started work on CLM-1001.")).toBeVisible();
});

test("an over-limit claim waits for a handler's sign-off", async ({
  page,
  request,
}) => {
  await request.post(`${api}/api/claims/CLM-1002/start`);
  await request.post(`${api}/api/claims/CLM-1002/decision`, {
    data: {
      outcome: "approve",
      payout: 1150,
      explanation,
      policy_section: "Section 5, Baggage and Personal Effects",
    },
  });
  const payment = await request.post(`${api}/api/claims/CLM-1002/payment`, {
    data: { amount: 1150 },
  });
  expect(payment.status()).toBe(409);

  await page.goto("/claims/CLM-1002");
  await expect(
    page.getByText("Waiting for a handler's sign-off"),
  ).toBeVisible();
  await expect(page.getByText("Waiting for sign-off")).toBeVisible();
  await expect(page.getByText(/payment is blocked/)).toBeVisible();
  await expect(page.getByText(/\$1,150\.00/).first()).toBeVisible();
});

test("the agent's instructions are shown and cannot be edited", async ({
  page,
}) => {
  await page.goto("/instructions");
  await expect(
    page.getByRole("heading", { name: "Agent instructions" }),
  ).toBeVisible();
  await expect(page.getByText(/You are the UnderCover Agent/)).toBeVisible();
  await expect(page.getByRole("textbox")).toHaveCount(0);
  await expect(page.getByRole("button")).toHaveCount(0);
});
