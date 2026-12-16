import { useState } from "react";
import { api } from "../api/client";

type Note = { id: string; content: string };
type Match = Record<string, string | number | boolean | null>;

export function CompanionMemoryPanel({ enabled }: { enabled: boolean }) {
  const [notes, setNotes] = useState<Note[] | null>(null);
  const [editing, setEditing] = useState<string>();
  const [draft, setDraft] = useState("");
  const [query, setQuery] = useState("");
  const [matches, setMatches] = useState<Match[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Memory could not be updated.");
    } finally {
      setBusy(false);
    }
  }

  return <details className="companion-memory-panel">
    <summary onClick={() => { if (!notes && !busy) void run(async () => setNotes(await api.listMemoryNotes())); }}>Manage AI memory</summary>
    {error && <p role="alert">{error}</p>}
    <p>Correct recalled facts by editing their original record. Add a memory note for a preference or detail you want Companion to remember.</p>
    {notes?.map(note => <div key={note.id}>
      <p>{note.content}</p>
      <button type="button" disabled={busy} onClick={() => { setEditing(note.id); setDraft(note.content); }}>Edit note</button>
      <button type="button" disabled={busy} onClick={() => {
        if (!window.confirm("Delete this memory note?")) return;
        void run(async () => {
          await api.removeMemoryNote(note.id);
          setNotes(current => current?.filter(item => item.id !== note.id) ?? []);
          if (editing === note.id) { setEditing(undefined); setDraft(""); }
          setMatches(null);
        });
      }}>Delete note</button>
    </div>)}
    <form onSubmit={event => {
      event.preventDefault();
      if (!draft.trim()) return;
      void run(async () => {
        const saved = await api.saveMemoryNote(draft, editing);
        setNotes(current => editing ? (current ?? []).map(note => note.id === saved.id ? saved : note) : [saved, ...(current ?? [])]);
        setEditing(undefined);
        setDraft("");
        setMatches(null);
      });
    }}>
      <label>{editing ? "Edit memory note" : "New memory note"}<textarea value={draft} maxLength={600} onChange={event => setDraft(event.target.value)} /></label>
      <button type="submit" disabled={busy || !draft.trim()}>{editing ? "Save correction" : "Add note"}</button>
    </form>
    {enabled && <form onSubmit={event => {
      event.preventDefault();
      if (query.trim()) void run(async () => setMatches(await api.inspectMemory(query)));
    }}>
      <label>Preview matching memories<input value={query} maxLength={400} onChange={event => setQuery(event.target.value)} /></label>
      <button type="submit" disabled={busy || !query.trim()}>Preview locally</button>
      {matches && (matches.length ? <ul>{matches.map((match, index) => <li key={index}>
        <strong>{match.record} · {match.date}</strong>
        <p>{Object.entries(match).filter(([key]) => key !== "record" && key !== "date").map(([key, value]) => `${key}: ${value}`).join(" · ")}</p>
      </li>)}</ul> : <p>No matching records.</p>)}
    </form>}
  </details>;
}
