import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { api } from "../api/client";
import { WellbeingReports } from "./WellbeingReports";

vi.mock("../api/client", () => ({ api: { getWellbeingReport: vi.fn() } }));
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

it("requests journal tags only when selected and offers a printable report", async () => {
  vi.mocked(api.getWellbeingReport).mockResolvedValue({
    start: "2025-01-01", end: "2025-01-07", overview: "You logged wellness information on 2 of 7 days.",
    goal_progression: [], journal_themes: [{ label: "running", entries: 1 }], associations: [],
    statistics: {
      mood: { entries: 0, mood_average: null, stress_average: null, energy_average: null },
      emotions: { entries: 0, labels: [] }, journal: { entries: 1, days_logged: 1 },
      sleep: { entries: 0, hours_average: null, quality_average: null },
      habits: { entries: 0, completed: 0, by_habit: [] },
      activity: { entries: 0, minutes: 0, days_logged: 0 },
      goals: { entries: 0, currently_completed: 0, current_status: [] },
    },
    observations: [], warnings: ["No mood records."], suggestions: [],
  });
  const print = vi.spyOn(window, "print").mockImplementation(() => {});
  render(<WellbeingReports />);
  const checkbox = screen.getByRole("checkbox", { name: /Include my journal tags/ }) as HTMLInputElement;
  expect(checkbox.checked).toBe(false);
  fireEvent.click(checkbox);
  fireEvent.click(screen.getByRole("button", { name: "View report" }));
  const printButton = await screen.findByRole("button", { name: "Print or save as PDF" });
  expect(api.getWellbeingReport).toHaveBeenCalledWith("weekly", "", "", true);
  expect(screen.getByText("running (1 entries)")).toBeTruthy();
  fireEvent.click(printButton);
  expect(print).toHaveBeenCalledOnce();
});
