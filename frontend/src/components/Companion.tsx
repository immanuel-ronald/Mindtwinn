import { FormEvent, KeyboardEvent, ReactNode, useEffect, useRef, useState } from "react";
import { api } from "../api/client";
import { CompanionConversation, CompanionMessage } from "../types";
import { CompanionMemoryPanel } from "./CompanionMemoryPanel";
import "./Companion.css";

interface SpeechRecognitionResultEvent extends Event {
  results: ArrayLike<ArrayLike<{ transcript: string }>>;
}

interface SpeechRecognitionErrorEvent {
  error: string;
}

interface SpeechRecognitionInstance {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((event: SpeechRecognitionResultEvent) => void) | null;
  onerror: ((event: SpeechRecognitionErrorEvent) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
}

interface SpeechRecognitionConstructor {
  new(): SpeechRecognitionInstance;
}

const speechWindow = typeof window === "undefined" ? undefined : window as Window & {
  SpeechRecognition?: SpeechRecognitionConstructor;
  webkitSpeechRecognition?: SpeechRecognitionConstructor;
};
const SpeechRecognitionAPI = speechWindow?.SpeechRecognition || speechWindow?.webkitSpeechRecognition;
const errorText = (error: unknown) => error instanceof Error ? error.message : "The request failed. Please try again.";

const PAGE_SIZE = 40;

const replyHeading = /^#{1,6}\s+(.+?)\s*#*$/;
const replyListItem = /^(?:([-+*•])|(\d+)[.)])\s+(.+)$/;
const replyDivider = /^(?:-{2,}|\*{3,}|_{3,})$/;

function replyInline(text: string) {
  return text.split(/(\*\*[^*\n]+\*\*|__[^_\n]+__|\*[^*\n]+\*|`[^`\n]+`)/g).map((part, index) => {
    if (index % 2 === 0) return part;
    if (part.startsWith("**") || part.startsWith("__")) return <strong key={index}>{part.slice(2, -2)}</strong>;
    if (part.startsWith("`")) return <code key={index}>{part.slice(1, -1)}</code>;
    return <em key={index}>{part.slice(1, -1)}</em>;
  });
}

function replyBlocks(content: string): ReactNode[] {
  const blocks: ReactNode[] = [];
  const lines = content.split("\n").map(line => line.trim());
  let index = 0;
  while (index < lines.length) {
    const start = index;
    const line = lines[index++];
    if (!line) continue;
    const heading = line.match(replyHeading);
    const firstItem = line.match(replyListItem);
    if (heading) {
      blocks.push(<h3 key={start}>{replyInline(heading[1])}</h3>);
    } else if (firstItem) {
      const ordered = Boolean(firstItem[2]);
      const items = [firstItem[3]];
      while (index < lines.length) {
        const next = lines[index].match(replyListItem);
        if (!next || Boolean(next[2]) !== ordered) break;
        items.push(next[3]);
        index++;
      }
      const children = items.map((item, offset) => <li key={offset}>{replyInline(item)}</li>);
      blocks.push(ordered ? <ol key={start} start={Number(firstItem[2])}>{children}</ol> : <ul key={start}>{children}</ul>);
    } else if (replyDivider.test(line)) {
      blocks.push(<hr key={start} />);
    } else {
      const paragraph = [line];
      while (index < lines.length && lines[index] && !replyHeading.test(lines[index])
        && !replyListItem.test(lines[index]) && !replyDivider.test(lines[index])) {
        paragraph.push(lines[index++]);
      }
      blocks.push(<p key={start}>{replyInline(paragraph.join("\n"))}</p>);
    }
  }
  return blocks;
}

function MessageContent({ message }: { message: CompanionMessage }) {
  if (message.role !== "assistant") return <p>{message.content}</p>;
  const [body, references] = message.content.replace(/\r\n/g, "\n").split("\n\nSources\n", 2);
  return <div className="companion-reply">{replyBlocks(body)}{references && <ul aria-label="Sources">
    {references.split("\n").map(line => {
      const [title, url, attribution] = line.split(" | ");
      return url && /^https:\/\//.test(url)
        ? <li key={line}><a href={url} target="_blank" rel="noreferrer">{title}</a>{attribution && <small> {attribution}</small>}</li>
        : <li key={line}>{line}</li>;
    })}
  </ul>}</div>;
}

export function Companion() {
  const [conversations, setConversations] = useState<CompanionConversation[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [messages, setMessages] = useState<CompanionMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [consentedConversations, setConsentedConversations] = useState<Set<string>>(() => new Set());
  const [includeContext, setIncludeContext] = useState(false);
  const [memoryEnabled, setMemoryEnabled] = useState(false);
  const [includeMemory, setIncludeMemory] = useState(false);
  const [memoryClears, setMemoryClears] = useState(0);
  const [savingMemory, setSavingMemory] = useState(false);
  const [hasOlder, setHasOlder] = useState(false);
  const [loadingOlder, setLoadingOlder] = useState(false);
  const [loading, setLoading] = useState(true);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [sending, setSending] = useState(false);
  const [listening, setListening] = useState(false);
  const [error, setError] = useState("");
  const [saveNotice, setSaveNotice] = useState("");
  const recognition = useRef<SpeechRecognitionInstance | null>(null);
  const consent = selectedId !== null && consentedConversations.has(selectedId);
  const selectedConversation = conversations.find(item => item.id === selectedId) || null;

  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const items = await api.listCompanionConversations();
        if (!active) return;
        setConversations(items);
        if (items.length) {
          setSelectedId(items[0].id);
          const page = await api.listCompanionMessages(items[0].id, PAGE_SIZE);
          if (!active) return;
          setMessages(page);
          setHasOlder(page.length === PAGE_SIZE);
        }
      } catch (loadError) {
        if (active) setError(errorText(loadError));
      } finally {
        if (active) setLoading(false);
      }
    };
    void load();
    void api.getCompanionMemory().then(settings => {
      if (active) setMemoryEnabled(settings.enabled);
    }).catch(loadError => {
      if (active) setError(errorText(loadError));
    });
    return () => {
      active = false;
      recognition.current?.stop();
    };
  }, []);

  const openConversation = async (conversationId: string) => {
    setSelectedId(conversationId);
    setMessages([]);
    setDraft("");
    setIncludeContext(false);
    setIncludeMemory(false);
    setHasOlder(false);
    setError("");
    setLoadingMessages(true);
    try {
      const page = await api.listCompanionMessages(conversationId, PAGE_SIZE);
      setMessages(page);
      setHasOlder(page.length === PAGE_SIZE);
    } catch (loadError) {
      setError(errorText(loadError));
    } finally {
      setLoadingMessages(false);
    }
  };

  const loadOlder = async () => {
    if (!selectedId || !messages.length || loadingOlder) return;
    setLoadingOlder(true);
    setError("");
    try {
      const page = await api.listCompanionMessages(selectedId, PAGE_SIZE, messages[0].id);
      setMessages(current => [...page, ...current]);
      setHasOlder(page.length === PAGE_SIZE);
    } catch (loadError) {
      setError(errorText(loadError));
    } finally {
      setLoadingOlder(false);
    }
  };

  const changeMemory = async (enable: boolean, clear = false) => {
    if (clear && !window.confirm("Clear Companion memory? This deletes your memory notes and excludes older records from AI recall. Your saved journal, wellness records, and conversations remain available to you.")) return;
    setSavingMemory(true);
    setError("");
    try {
      if (clear) {
        await api.clearCompanionMemory();
        setMemoryClears(current => current + 1);
      } else {
        await api.setCompanionMemory(enable);
      }
      setMemoryEnabled(enable);
      setIncludeMemory(false);
    } catch (failure) {
      setError(errorText(failure));
    } finally {
      setSavingMemory(false);
    }
  };

  const startConversation = async () => {
    setError("");
    try {
      const conversation = await api.createCompanionConversation();
      setConversations(current => [conversation, ...current]);
      setSelectedId(conversation.id);
      setMessages([]);
      setDraft("");
      setIncludeContext(false);
      setIncludeMemory(false);
      setHasOlder(false);
    } catch (createError) {
      setError(errorText(createError));
    }
  };

  const setConversationConsent = (conversationId: string, allowed: boolean) => {
    setConsentedConversations(current => {
      const next = new Set(current);
      if (allowed) next.add(conversationId);
      else next.delete(conversationId);
      return next;
    });
  };

  const deleteConversation = async () => {
    if (!selectedConversation || !window.confirm("Delete this conversation and all of its messages?")) return;
    const removedId = selectedConversation.id;
    try {
      await api.deleteCompanionConversation(removedId);
      setConversationConsent(removedId, false);
      const remaining = conversations.filter(item => item.id !== removedId);
      setConversations(remaining);
      setMessages([]);
      setSelectedId(null);
      setDraft("");
      setError("");
      if (remaining.length) await openConversation(remaining[0].id);
    } catch (deleteError) {
      setError(errorText(deleteError));
    }
  };

  const saveToJournal = async () => {
    if (!selectedConversation || !messages.length) return;
    if (!window.confirm("Copy the messages currently loaded to your private journal?")) return;
    const content = messages.map(message => `${message.role === "user" ? "You" : "MindTwinn Companion"}:\n${message.content}`).join("\n\n").slice(0, 20000);
    try {
      await api.createJournal({
        title: `Companion: ${selectedConversation.title}`.slice(0, 200),
        content,
        tags: ["companion"],
        is_private: true,
      });
      setSaveNotice("Saved as a private journal entry.");
      setError("");
    } catch (saveError) {
      setError(errorText(saveError));
    }
  };

  const sendMessage = async (event?: FormEvent) => {
    event?.preventDefault();
    const content = draft.trim();
    if (!selectedId || !content || sending) return;
    if (!consent) {
      setError("Allow AI replies for this conversation before sending a message.");
      return;
    }
    setSending(true);
    setError("");
    try {
      const result = await api.sendCompanionMessage(selectedId, {
        content,
        consent_to_ai_processing: true,
        include_wellness_context: includeContext,
        include_memory: memoryEnabled && includeMemory,
      });
      setMessages(current => [...current, result.user_message, result.assistant_message]);
      setConversations(current => current.map(item => item.id === selectedId
        ? { ...item, title: item.title === "New conversation" ? content.slice(0, 157) + (content.length > 160 ? "..." : "" ) : item.title, updated_at: result.assistant_message.created_at }
        : item));
      setDraft("");
      setIncludeContext(false);
      setIncludeMemory(false);
    } catch (sendError) {
      setError(errorText(sendError));
    } finally {
      setSending(false);
    }
  };

  const toggleVoice = () => {
    if (!SpeechRecognitionAPI) {
      setError("Speech recognition is not available in this browser. You can type your message instead.");
      return;
    }
    if (listening) {
      recognition.current?.stop();
      setListening(false);
      return;
    }
    setError("");
    try {
      const instance = new SpeechRecognitionAPI();
      instance.lang = navigator.language || "en-US";
      instance.continuous = false;
      instance.interimResults = false;
      instance.onresult = event => {
        const transcript = Array.from(event.results).map(result => result[0]?.transcript || "").join(" ").trim();
        if (transcript) setDraft(current => current ? `${current} ${transcript}` : transcript);
      };
      instance.onerror = event => {
        setError(event.error === "not-allowed" || event.error === "service-not-allowed"
          ? "Microphone permission was denied. You can type your message instead."
          : "Speech recognition stopped. You can review the text or type instead.");
      };
      instance.onend = () => setListening(false);
      recognition.current = instance;
      instance.start();
      setListening(true);
    } catch {
      setListening(false);
      setError("Could not start speech recognition. You can type your message instead.");
    }
  };

  const handleInputKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void sendMessage();
    }
  };

  return <section className="companion-layout" aria-label="MindTwinn Companion">
    <div className="companion-sidebar" role="complementary" aria-label="Companion conversations">
      <div className="companion-sidebar-head"><h2>Conversations</h2><button className="new-conversation" onClick={() => void startConversation()} disabled={loading || sending || loadingMessages || loadingOlder} aria-label="Start a new conversation" title="New conversation">＋</button></div>
      <div className="conversation-list" aria-label="Previous conversations">
        {loading && <div className="companion-loading" role="status">Loading conversations…</div>}
        {!loading && conversations.map(conversation => <button className={`conversation-choice${selectedId === conversation.id ? " selected" : ""}`} key={conversation.id} disabled={sending || loadingMessages || loadingOlder} onClick={() => void openConversation(conversation.id)} aria-current={selectedId === conversation.id ? "page" : undefined}>
          <strong>{conversation.title}</strong><small>{new Date(conversation.updated_at).toLocaleDateString()}</small>
        </button>)}
        {!loading && !conversations.length && <p className="conversation-empty">Your conversations will appear here.</p>}
      </div>
    </div>

    <div className="companion-main">
      {selectedConversation ? <>
        <header className="companion-header"><div><span className="eyebrow">MINDTWINN COMPANION</span><h2>{selectedConversation.title}</h2></div><div className="companion-header-actions"><button className="save-conversation" onClick={() => void saveToJournal()} disabled={!messages.length || loadingOlder}>Save loaded messages as journal</button><button className="delete-conversation" onClick={() => void deleteConversation()} disabled={sending || loadingMessages || loadingOlder} aria-label="Delete conversation" title="Delete conversation">⌫</button></div></header>
          {saveNotice && <div className="save-notice" role="status">{saveNotice}<button onClick={() => setSaveNotice("")} aria-label="Dismiss saved notice">×</button></div>}
        <div className="companion-messages" role="log" aria-live="polite" aria-label="Conversation messages">
          {loadingMessages && <div className="companion-loading" role="status">Loading messages…</div>}
          {!loadingMessages && messages.length === 0 && <div className="companion-welcome"><span className="companion-mark">✳</span><h3>A place to think out loud.</h3><p>Share what is on your mind, at your own pace.</p></div>}
          {hasOlder && <button type="button" className="save-conversation" disabled={loadingOlder || sending} onClick={() => void loadOlder()}>{loadingOlder ? "Loading..." : "Load older messages"}</button>}
          {messages.map(message => <article className={`chat-message ${message.role}`} key={message.id}><span>{message.role === "user" ? "You" : "MindTwinn Companion"}{message.context_shared && <small> · selected context shared</small>}</span><MessageContent message={message} /></article>)}
          {sending && <div className="companion-loading" role="status"><span className="loading-dot" /> Companion is thinking…</div>}
        </div>
        <CompanionMemoryPanel key={memoryClears} enabled={memoryEnabled} />
        <form className="companion-composer" onSubmit={event => void sendMessage(event)}>
          {error && <div className="companion-error" role="alert"><span>{error}</span><button type="button" onClick={() => void sendMessage()} disabled={sending || !draft.trim() || !consent}>Retry</button></div>}
          <div className="consent-options">
            <label><input type="checkbox" checked={consent} onChange={event => setConversationConsent(selectedConversation.id, event.target.checked)} /><span>Allow AI replies in this conversation while Companion is open.</span></label>
            <label><input type="checkbox" checked={includeContext} onChange={event => setIncludeContext(event.target.checked)} /><span>Include a limited selection of my wellness records for context.</span></label>
          </div>
          <div className="consent-options">
            <label><input type="checkbox" checked={memoryEnabled} disabled={savingMemory || sending} onChange={event => void changeMemory(event.target.checked)} /><span>Enable Companion memory for this account.</span></label>
            {memoryEnabled && <label><input type="checkbox" checked={includeMemory} onChange={event => setIncludeMemory(event.target.checked)} /><span>Include relevant historical records and prior chats with this message.</span></label>}
            <button type="button" className="save-conversation" disabled={savingMemory || sending} onClick={() => void changeMemory(false, true)}>Clear memory</button>
          </div>
          <div className="provider-disclosure">Your messages and recent turns go to the configured AI provider. Uncheck AI replies to revoke permission. Wellness records and prior chats are optional for each message.</div>
          <div className="input-row">
            <button type="button" className={`voice-button${listening ? " listening" : ""}`} onClick={toggleVoice} aria-label={listening ? "Stop voice input" : "Start voice input"} title={SpeechRecognitionAPI ? "Voice input" : "Voice input unavailable in this browser"} disabled={!SpeechRecognitionAPI || sending}>{listening ? "■" : "◉"}</button>
            <textarea value={draft} onChange={event => setDraft(event.target.value)} onKeyDown={handleInputKeyDown} maxLength={4000} rows={2} aria-label="Write a message" placeholder="Write what is on your mind…" disabled={!selectedId || sending} />
            <button className="primary send-button" type="submit" disabled={!draft.trim() || !consent || sending} aria-label="Send message" title="Send message">{sending ? "…" : "➤"}</button>
          </div>
          <div className="composer-foot"><span>{listening ? "Listening… review and edit the transcript before sending." : SpeechRecognitionAPI ? "Voice recognition depends on browser support and permission." : "Voice recognition is unavailable here; text input is ready."}</span><span>{draft.length}/4000</span></div>
        </form>
      </> : <div className="companion-empty-state"><span className="companion-mark">✳</span><h2>Companion</h2><p>Start a private conversation whenever you want to talk something through.</p><button className="primary" onClick={() => void startConversation()}>＋ New conversation</button></div>}
    </div>
  </section>;
}