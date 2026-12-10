import { cleanup, fireEvent, render, screen } from "@testing-library/react";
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