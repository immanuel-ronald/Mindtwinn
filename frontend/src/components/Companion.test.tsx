import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { api } from "../api/client";
import { Companion } from "./Companion";

vi.mock("../api/client", () => ({
  api: {
    createCompanionConversation: vi.fn(),
    createJournal: vi.fn(),
    deleteCompanionConversation: vi.fn(),
    listCompanionConversations: vi.fn(),
    listCompanionMessages: vi.fn(),
    getCompanionMemory: vi.fn(),
    sendCompanionMessage: vi.fn(),
  },
}));

const conversation = {
  id: "e99a89ca-c2d8-4e5f-82bb-59d396074c3e",
  user_id: "8c3f6d72-96a0-4a24-9318-6dfdb70c98aa",
  title: "New conversation",
  created_at: "2026-10-20T00:00:00Z",
  updated_at: "2026-10-20T00:00:00Z",
};

describe("Companion", () => {
  afterEach(() => cleanup());

  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(api.listCompanionConversations).mockResolvedValue([]);
    vi.mocked(api.listCompanionMessages).mockResolvedValue([]);
    vi.mocked(api.getCompanionMemory).mockResolvedValue({ enabled: false });
    vi.mocked(api.createCompanionConversation).mockResolvedValue(conversation);
  });

  it("keeps text input available when speech recognition is unsupported", async () => {
    render(<Companion />);
    fireEvent.click(await screen.findByRole("button", { name: "＋ New conversation" }));

    const messageInput = await screen.findByRole("textbox", { name: "Write a message" });
    expect(screen.getByRole("button", { name: "Start voice input" }).hasAttribute("disabled")).toBe(true);
    expect((messageInput as HTMLTextAreaElement).disabled).toBe(false);
    expect(screen.getByText("Voice recognition is unavailable here; text input is ready.")).toBeTruthy();
  });

  it("loads older messages before the current page", async () => {
    const message = (index: number) => ({
      id: String(index),
      conversation_id: conversation.id,
      user_id: conversation.user_id,
      role: "user" as const,
      content: `Message ${index}`,
      context_shared: false,
      created_at: conversation.created_at,
    });
    vi.mocked(api.listCompanionConversations).mockResolvedValue([conversation]);
    vi.mocked(api.listCompanionMessages)
      .mockResolvedValueOnce(Array.from({ length: 40 }, (_, index) => message(index + 2)))
      .mockResolvedValueOnce([message(1)]);
    render(<Companion />);
    fireEvent.click(await screen.findByRole("button", { name: "Load older messages" }));

    const older = await screen.findByText("Message 1");
    expect(older.parentElement?.nextElementSibling?.textContent).toContain("Message 2");
    expect(api.listCompanionMessages).toHaveBeenLastCalledWith(conversation.id, 40, "2");
  });

  it("renders formatting in saved replies while preserving the original user message", async () => {
    const base = {
      conversation_id: conversation.id, user_id: conversation.user_id,
      created_at: conversation.created_at, context_shared: false,
    };
    vi.mocked(api.listCompanionConversations).mockResolvedValue([conversation]);
    vi.mocked(api.listCompanionMessages).mockResolvedValue([
      { ...base, id: "user", role: "user", content: "What does ### mean?" },
      { ...base, id: "assistant", role: "assistant", content: [
        "Start simple.",
        "",
        "### A short plan",
        "- **Pick one activity.**",
        "- Try it *today*.",
        "",
        "1. Take a break.",
        "2. Check in again.",
        "",
        "<strong>HTML stays text</strong>",
        "",
        "Sources",
        "[1] Source title | https://example.com/reference",
      ].join("\r\n") },
    ]);
    render(<Companion />);
    await screen.findByRole("heading", { name: "A short plan" });

    expect(screen.getByText("What does ### mean?")).toBeTruthy();
    expect(screen.getByText("Pick one activity.").tagName).toBe("STRONG");
    expect(screen.getByText("today").tagName).toBe("EM");
    expect(screen.getByText("Take a break.").closest("ol")).toBeTruthy();
    expect(screen.getByText("Pick one activity.").closest("ul")).toBeTruthy();
    expect(screen.getByText("<strong>HTML stays text</strong>").tagName).toBe("P");
    expect(screen.getByRole("link", { name: "[1] Source title" }).getAttribute("href")).toBe("https://example.com/reference");
  });

  it("keeps send permission scoped to one conversation and allows revocation", async () => {
    const other = { ...conversation, id: "another-conversation", title: "Another conversation" };
    vi.mocked(api.listCompanionConversations).mockResolvedValue([conversation, other]);
    const message = (id: string, role: "user" | "assistant", content: string) => ({
      id, role, content, conversation_id: conversation.id, user_id: conversation.user_id,
      created_at: conversation.created_at, context_shared: false,
    });
    vi.mocked(api.sendCompanionMessage)
      .mockResolvedValueOnce({
        user_message: message("1", "user", "First prompt"),
        assistant_message: message("2", "assistant", "First reply"),
      })
      .mockResolvedValueOnce({
        user_message: message("3", "user", "Follow-up prompt"),
        assistant_message: message("4", "assistant", "Follow-up reply"),
      });
    render(<Companion />);
    const input = await screen.findByRole("textbox", { name: "Write a message" });
    const permission = () => screen.getByRole("checkbox", { name: /Allow AI replies/ }) as HTMLInputElement;
    const share = screen.getByRole("checkbox", { name: /Include a limited selection/ }) as HTMLInputElement;
    const send = screen.getByRole("button", { name: "Send message" }) as HTMLButtonElement;

    fireEvent.change(input, { target: { value: "First prompt" } });
    expect(send.disabled).toBe(true);
    fireEvent.click(permission());
    fireEvent.click(share);
    fireEvent.click(send);
    await screen.findByText("First reply");
    expect(permission().checked).toBe(true);
    expect(share.checked).toBe(false);

    fireEvent.change(input, { target: { value: "Follow-up prompt" } });
    expect(send.disabled).toBe(false);
    fireEvent.click(send);
    await screen.findByText("Follow-up reply");
    expect(api.sendCompanionMessage).toHaveBeenNthCalledWith(2, conversation.id, {
      content: "Follow-up prompt", consent_to_ai_processing: true,
      include_wellness_context: false, include_memory: false,
    });

    fireEvent.click(screen.getByRole("button", { name: /Another conversation/ }));
    expect(permission().checked).toBe(false);
    const original = screen.getByRole("button", { name: /First prompt/ }) as HTMLButtonElement;
    await waitFor(() => expect(original.disabled).toBe(false));
    fireEvent.click(original);
    expect(permission().checked).toBe(true);
    await waitFor(() => expect(original.disabled).toBe(false));
    fireEvent.change(input, { target: { value: "Unsent draft" } });
    fireEvent.click(permission());
    expect(send.disabled).toBe(true);
    expect(api.sendCompanionMessage).toHaveBeenCalledTimes(2);
  });

  it("retains the draft and does not append history when sending fails", async () => {
    vi.mocked(api.sendCompanionMessage).mockRejectedValue(new Error("Companion AI is not configured."));
    render(<Companion />);
    fireEvent.click(await screen.findByRole("button", { name: "＋ New conversation" }));

    const messageInput = await screen.findByRole("textbox", { name: "Write a message" }) as HTMLTextAreaElement;
    fireEvent.change(messageInput, { target: { value: "A message that needs a reply" } });
    fireEvent.click(screen.getAllByRole("checkbox")[0]);
    fireEvent.click(screen.getByRole("button", { name: "Send message" }));

    expect(await screen.findByRole("alert")).toBeTruthy();
    expect(messageInput.value).toBe("A message that needs a reply");
    expect(screen.getByRole("log", { name: "Conversation messages" }).querySelector(".chat-message")).toBeNull();
    expect(api.sendCompanionMessage).toHaveBeenCalledWith(conversation.id, {
      content: "A message that needs a reply",
      consent_to_ai_processing: true,
      include_wellness_context: false,
      include_memory: false,
    });
  });
});