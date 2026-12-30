import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

describe("sign-in persistence", () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    vi.resetModules();
    vi.stubGlobal("fetch", vi.fn().mockImplementation(async () =>
      new Response(JSON.stringify({ access_token: "synthetic-access", refresh_token: "synthetic-refresh" }))
    ));
  });

  afterEach(() => vi.unstubAllGlobals());

  it.each([
    { remember: false, expected: "sessionStorage", other: "localStorage" },
    { remember: true, expected: "localStorage", other: "sessionStorage" },
  ] as const)("restores the session from $expected and clears it on logout", async ({ remember, expected, other }) => {
    const { api } = await import("./client");
    await api.login("session-test@example.com", "synthetic-password", remember);

    expect(window[expected].getItem("access_token")).toBe("synthetic-access");
    expect(window[expected].getItem("refresh_token")).toBe("synthetic-refresh");
    expect(window[other].getItem("access_token")).toBeNull();
    expect(window[other].getItem("refresh_token")).toBeNull();

    vi.resetModules();
    const restored = (await import("./client")).api;
    expect(restored.getToken()).toBe("synthetic-access");
    restored.logout();
    for (const storage of [localStorage, sessionStorage]) {
      expect(storage.getItem("access_token")).toBeNull();
      expect(storage.getItem("refresh_token")).toBeNull();
    }
  });
});
