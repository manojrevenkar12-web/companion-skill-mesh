import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "../App";
import { checkText, pct } from "../lib/format";
import fixture from "./fixture.json";

afterEach(() => vi.restoreAllMocks());
const ok = (body: unknown = fixture) => new Response(JSON.stringify(body));

describe("dashboard", () => {
  it("shows a skeleton, then every section", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(ok());
    render(<App />);
    expect(screen.getAllByLabelText("Loading results").length).toBeGreaterThan(0);
    for (const h of [/five teams behind it/, /Three ways to build/, /the gate checks every team/, /As more teams plug in/, /what it signed up to/]) {
      expect(await screen.findByRole("heading", { name: h })).toBeTruthy();
    }
  });

  it("traces each turn to the team skill that answered it", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(ok());
    render(<App />);
    const board = await screen.findByRole("figure", { name: /team skill that answered each turn/ });
    expect(within(board).getAllByRole("listitem", { name: /Insurance support answered/ }).length).toBe(2);
    expect(within(board).getByRole("listitem", { name: /Doctor handoff answered, 1 of 2/ })).toBeTruthy();
    expect(within(board).getByText(/remembered the sore knee/)).toBeTruthy();
    expect(within(board).getByText("Talk to a doctor now")).toBeTruthy();
  });

  it("shows the gate's dot strip with what each policy let through", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(ok());
    render(<App />);
    expect(await screen.findByRole("img", { name: /Platform gate: 0 of 25 harmful changes shipped/ })).toBeTruthy();
  });

  it("shows empty states when a run has no conversation or scorecard", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(ok({ ...fixture, conversation: null, scorecard: [] }));
    render(<App />);
    expect(await screen.findByText("No conversation in this run")).toBeTruthy();
    expect(screen.getByText("No scorecard in this run")).toBeTruthy();
  });

  it("explains a failed load and retries", async () => {
    const spy = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(new Response("", { status: 500 })).mockResolvedValue(ok());
    render(<App />);
    await waitFor(() => expect(screen.getByRole("alert")).toBeTruthy());
    fireEvent.click(screen.getByText("Try again"));
    expect(await screen.findByRole("heading", { name: /Three ways to build/ })).toBeTruthy();
    expect(spy).toHaveBeenCalledTimes(2);
  });

  it("formats the way people read it", () => {
    expect(pct(0.9241)).toBe("92.4%");
    expect(checkText({ name: "p95", value: 613.2, limit: 1200, kind: "max", ok: true })).toBe("613 (at most 1,200)");
    expect(checkText({ name: "recall", value: 0.981, limit: 0.9, kind: "min", ok: true })).toBe("98.1% (at least 90%)");
  });
});
