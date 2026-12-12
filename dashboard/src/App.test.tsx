import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";

import { App } from "./App";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("moves between the queue and the agent's instructions", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn((input: string | URL | Request) => {
      const url = input instanceof Request ? input.url : input.toString();
      const body = url.endsWith("/api/claims")
        ? []
        : {
            instructions: "You are the UnderCover Agent.",
          };
      return Promise.resolve(new Response(JSON.stringify(body)));
    }),
  );
  render(<App />);
  expect(
    await screen.findByRole("heading", { name: "Claims queue" }),
  ).toBeDefined();
  fireEvent.click(screen.getByRole("link", { name: "Agent instructions" }));
  expect(
    await screen.findByRole("heading", { name: "Agent instructions" }),
  ).toBeDefined();
  expect(screen.getByText("You are the UnderCover Agent.")).toBeDefined();
});
