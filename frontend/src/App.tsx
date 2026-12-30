import { FormEvent, ReactNode, useEffect, useId, useState } from "react";
import { api } from "./api/client";
import { Companion } from "./components/Companion";
import { WellbeingReports } from "./components/WellbeingReports";
import "./auth-reset.css";
import {
  Activity,
  ActivitySummaryItem,
  CrossDimensionRelationship,
  DashboardData,
  DigitalTwinProfile,
  DigitalTwinSnapshot,
  EmotionEntry,
  Goal,
  Habit,
  HabitSummary,
  Insight,
  JournalEntry,
  MoodEntry,
  Recommendation,
  SleepEntry,
  SleepSummary,
  User,
} from "./types";
import "./index.css";
import "./workspace.css";

type View =
  | "dashboard"
  | "twin"
  | "journal"
  | "mood"
  | "sleep"
  | "habits"
  | "goals"
  | "reports"
  | "companion"
  | "settings";

const navigation: Array<[View, string, string]> = [
  ["dashboard", "Dashboard", "⌂"],
  ["twin", "Digital Twin", "◈"],
  ["journal", "Journal", "▤"],
  ["mood", "Emotions", "◒"],
  ["sleep", "Sleep", "☾"],
  ["habits", "Habits & Activity", "◇"],
  ["goals", "Goals", "⚑"],
  ["reports", "Reports", "▥"],
  ["companion", "Companion", "✳"],
  ["settings", "Settings", "⚙"],
];

const errorText = (error: unknown) =>
  error instanceof Error ? error.message : "Something went wrong. Please try again.";

export function App() {
  const [user, setUser] = useState<User | null>(null);
  const [view, setView] = useState<View>("dashboard");
  const [theme, setTheme] = useState(() => localStorage.getItem("workspace-theme") === "dusk" ? "dusk" : "lagoon");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [journals, setJournals] = useState<JournalEntry[]>([]);
  const [moods, setMoods] = useState<MoodEntry[]>([]);
  const [emotions, setEmotions] = useState<EmotionEntry[]>([]);
  const [insights, setInsights] = useState<Insight[]>([]);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [twin, setTwin] = useState<DigitalTwinProfile | null>(null);
  const [habits, setHabits] = useState<Habit[]>([]);
  const [habitSummaries, setHabitSummaries] = useState<HabitSummary[]>([]);
  const [sleep, setSleep] = useState<SleepEntry[]>([]);
  const [sleepSummary, setSleepSummary] = useState<SleepSummary | null>(null);
  const [activities, setActivities] = useState<Activity[]>([]);
  const [activitySummary, setActivitySummary] = useState<ActivitySummaryItem[]>([]);
  const [goals, setGoals] = useState<Goal[]>([]);

  const refresh = async () => {
    setLoading(true);
    setError("");
    try {
      const [
        me,
        dash,
        journalList,
        moodList,
        emotionList,
        insightList,
        recList,
        twinProfile,
        habitList,
        habitSummList,
        sleepList,
        sleepSumm,
        activityList,
        activitySumm,
        goalList,
      ] = await Promise.all([
        api.getMe(),
        api.getDashboard(),
        api.listJournals(),
        api.listMoods(),
        api.listEmotions(),
        api.listInsights(),
        api.listRecommendations(),
        api.getDigitalTwinProfile(),
        api.listHabits(),
        api.getHabitSummary().catch(() => []),
        api.listSleep(),
        api.getSleepSummary().catch(() => null),
        api.listActivities(),
        api.getActivitySummary().catch(() => []),
        api.listGoals(),
      ]);
      setUser(me);
      setDashboard(dash);
      setJournals(journalList);
      setMoods(moodList);
      setEmotions(emotionList);
      setInsights(insightList);
      setRecommendations(recList);
      setTwin(twinProfile);
      setHabits(habitList);
      setHabitSummaries(habitSummList);
      setSleep(sleepList);
      setSleepSummary(sleepSumm);
      setActivities(activityList);
      setActivitySummary(activitySumm);
      setGoals(goalList);
    } catch (err) {
      api.logout();
      setUser(null);
      setError(errorText(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (new URLSearchParams(window.location.hash.slice(1)).has("reset_token")) {
      api.logout();
      setLoading(false);
    } else if (api.getToken()) {
      void refresh();
    } else {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const logout = () => setUser(null);
    window.addEventListener("mindtwin:unauthorized", logout);
    return () => window.removeEventListener("mindtwin:unauthorized", logout);
  }, []);

  if (loading) {
    return (
      <div className="splash">
        <div className="mark">M</div>
        <p>Preparing your private wellness space...</p>
      </div>
    );
  }

  if (!user) {
    return <Auth error={error} onAuthenticated={refresh} />;
  }

  const firstName = user.full_name.split(" ")[0];

  async function signOut() {
    try {
      await api.signOut();
    } catch (error) {
      window.alert("You were signed out locally. The server could not confirm that this session was revoked.");
    } finally {
      setUser(null);
    }
  }

  return (
    <div className="app-shell workspace" data-theme={theme}>
      <div className="workspace-bar">
        <button className="workspace-brand" onClick={() => setView("dashboard")}>
          <span className="workspace-mark" aria-hidden="true" /> MindTwinn
        </button>
        <nav className="workspace-nav" aria-label="Workspace">
          {(["dashboard", "twin", "companion", "reports"] as View[]).map(key => (
            <button key={key} aria-current={view === key ? "page" : undefined} onClick={() => setView(key)}>
              {key === "dashboard" ? "Overview" : navigation.find(item => item[0] === key)?.[1]}
            </button>
          ))}
          <details className="workspace-menu">
            <summary>Track &amp; manage</summary>
            <div>
              {navigation.filter(([key]) => !["dashboard", "twin", "companion", "reports"].includes(key)).map(([key, label]) => (
                <button key={key} aria-current={view === key ? "page" : undefined} onClick={event => {
                  event.currentTarget.closest("details")?.removeAttribute("open");
                  setView(key);
                }}>{label}</button>
              ))}
            </div>
          </details>
        </nav>
        <div className="workspace-actions">
          <button className="theme-switch" onClick={() => {
            const next = theme === "lagoon" ? "dusk" : "lagoon";
            setTheme(next);
            localStorage.setItem("workspace-theme", next);
          }} aria-label="Switch workspace theme">{theme === "lagoon" ? "Lagoon" : "Dusk"}</button>
          <button onClick={() => void signOut()} title={user.full_name}>Sign out</button>
        </div>
      </div>

      <main className="content">
        <header>
          <div>
            <span className="eyebrow">
              {new Date().toLocaleDateString(undefined, {
                weekday: "long",
                month: "long",
                day: "numeric",
              })}
            </span>
            <h1>
              {view === "dashboard"
                ? `Good day, ${firstName}.`
                : navigation.find(([key]) => key === view)?.[1]}
            </h1>
          </div>
          <div className="header-state">
            <span className="pulse" /> Digital Twin active
            <button
              className="icon-button"
              onClick={() => void refresh()}
              title="Refresh wellness data"
            >
              ↻
            </button>
          </div>
        </header>

        {error && <div className="alert">{error}</div>}

        {view === "dashboard" && (
          <section className="workspace-hero" aria-labelledby="workspace-title">
            <div className="workspace-intro">
              <h2 id="workspace-title">See how your days<br />connect.</h2>
              <p>Explore the patterns in your sleep, mood and routines. Bring what you notice into a private conversation.</p>
              <div className="workspace-ctas">
                <button onClick={() => setView("twin")}>Explore your Twin <span aria-hidden="true">↗</span></button>
                <button onClick={() => setView("companion")}>Open Companion <span aria-hidden="true">↗</span></button>
              </div>
            </div>
            <div className="ripple-scene" onPointerMove={event => {
              const bounds = event.currentTarget.getBoundingClientRect();
              event.currentTarget.style.setProperty("--ripple-x", `${event.clientX - bounds.left}px`);
              event.currentTarget.style.setProperty("--ripple-y", `${event.clientY - bounds.top}px`);
            }}>
              <div className="ripple-light" aria-hidden="true" />
              <div className="ripple-orb" aria-hidden="true" />
              <button className="ripple-chip chip-top" onClick={() => setView("mood")}>Mood</button>
              <button className="ripple-chip chip-right" onClick={() => setView("sleep")}>Sleep</button>
              <button className="ripple-chip chip-bottom" onClick={() => setView("habits")}>Routines</button>
            </div>
          </section>
        )}

        {view === "dashboard" && (
          <Dashboard
            data={dashboard}
            journals={journals}
            insights={insights}
            recommendations={recommendations}
            onNavigate={setView}
          />
        )}
        {view === "twin" && <Twin profile={twin} refresh={refresh} />}
        {view === "journal" && <Journal entries={journals} refresh={refresh} />}
        {view === "mood" && <Emotions moods={moods} emotions={emotions} refresh={refresh} />}
        {view === "sleep" && <SleepView entries={sleep} summary={sleepSummary} refresh={refresh} />}
        {view === "habits" && (
          <HabitsAndActivities
            habits={habits}
            habitSummaries={habitSummaries}
            activities={activities}
            activitySummary={activitySummary}
            refresh={refresh}
          />
        )}
        {view === "goals" && <GoalsView goals={goals} refresh={refresh} />}
        {view === "reports" && <WellbeingReports />}
        {view === "companion" && <Companion />}
        {view === "settings" && <Settings user={user} refresh={refresh} onSignOut={() => { void signOut(); }} />}
      </main>
    </div>
  );
}

function Auth({ error, onAuthenticated }: { error: string; onAuthenticated: () => Promise<void> }) {
  const resetTokenFromUrl =
    new URLSearchParams(window.location.hash.slice(1)).get("reset_token") || "";
  const [tokenToUse, setTokenToUse] = useState(resetTokenFromUrl);
  const [mode, setMode] = useState<"login" | "register" | "request-reset" | "reset-password">(
    resetTokenFromUrl ? "reset-password" : "login"
  );
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(false);
  const [confirmPassword, setConfirmPassword] = useState("");
  const [message, setMessage] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setMessage("");
    setSubmitting(true);
    try {
      if (mode === "request-reset") {
        const result = await api.requestPasswordReset(email);
        if (result.dev_reset_token) {
          setTokenToUse(result.dev_reset_token);
          window.location.hash = `reset_token=${result.dev_reset_token}`;
          setMode("reset-password");
          setMessage("Reset token verified! Please enter your new password below.");
        } else {
          setMessage(result.message);
        }
      } else if (mode === "reset-password") {
        if (password !== confirmPassword) {
          setMessage("Those passwords do not match.");
          setSubmitting(false);
          return;
        }
        const activeToken = tokenToUse || new URLSearchParams(window.location.hash.slice(1)).get("reset_token") || "";
        if (!activeToken) {
          setMessage("Reset token missing or expired. Please request a new link.");
          setSubmitting(false);
          return;
        }
        const result = await api.confirmPasswordReset(activeToken, password);
        setMessage(result.message);
        setMode("login");
        setPassword("");
        setConfirmPassword("");
        setTokenToUse("");
        window.history.replaceState({}, "", window.location.pathname);
      } else {
        if (mode === "register") {
          await api.signup(name, email, password);
        }
        await api.login(email, password, remember);
        await onAuthenticated();
      }
    } catch (err) {
      setMessage(errorText(err));
    } finally {
      setSubmitting(false);
    }
  };

  const title =
    mode === "register"
      ? "Create your space"
      : mode === "request-reset"
      ? "Reset your password"
      : mode === "reset-password"
      ? "Choose a new password"
      : "Welcome back";

  const subtitle =
    mode === "register"
      ? "Start noticing the patterns that shape your everyday rhythm."
      : mode === "request-reset"
      ? "Enter your account email to receive a secure password reset link."
      : mode === "reset-password"
      ? "Choose a new password with at least 8 characters."
      : "Your personal wellness snapshot is waiting.";

  return (
    <main className="auth">
      <div className="auth-art">
        <span className="eyebrow">MINDTWIN / PERSONAL WELLNESS & DIGITAL TWIN</span>
        <h1>
          Listen to your rhythm.<br />
          <em>Build your Twin.</em>
        </h1>
        <p>
          A grounded, evidence-aware platform combining daily reflections, mood and sleep
          tracking, habits, and an evolving personal Digital Twin.
        </p>
        <small>
          Your data is user-isolated and private. MindTwinn is an awareness tool and does not provide
          medical or psychiatric diagnoses.
        </small>
      </div>
      <form className="auth-form" onSubmit={submit}>
        <div className="mark">M</div>
        <h2>{title}</h2>
        <p className="muted">{subtitle}</p>
        {(error || message) && (
          <div className={`alert ${message.toLowerCase().includes("sent") || message.toLowerCase().includes("reset") ? "success" : ""}`}>
            {message || error}
          </div>
        )}
        {mode === "register" && (
          <Field label="Full name" value={name} onChange={setName} required />
        )}
        {mode !== "reset-password" && (
          <Field label="Email" type="email" name="username" autoComplete="username" value={email} onChange={setEmail} required />
        )}
        {(mode === "login" || mode === "register") && (
          <Field key={mode} label="Password" type="password" name="password" autoComplete={mode === "login" ? "current-password" : "new-password"} value={password} onChange={setPassword} required />
        )}
        {mode === "reset-password" && (
          <>
            <Field label="New password (min 8 chars)" type="password" autoComplete="new-password" value={password} onChange={setPassword} required />
            <Field label="Confirm new password" type="password" autoComplete="new-password" value={confirmPassword} onChange={setConfirmPassword} required />
          </>
        )}
        {mode === "login" && (
          <label className="remember-session">
            <input type="checkbox" checked={remember} onChange={event => setRemember(event.target.checked)} />
            Remember me on this device
          </label>
        )}
        <button className="primary wide" disabled={submitting}>
          {submitting
            ? "Processing..."
            : mode === "register"
            ? "Create account"
            : mode === "request-reset"
            ? "Send reset link"
            : mode === "reset-password"
            ? "Save new password"
            : "Sign in"}
        </button>
        {mode === "login" && (
          <button
            type="button"
            className="link auth-secondary"
            onClick={() => {
              setMode("request-reset");
              setMessage("");
            }}
          >
            Forgot your password?
          </button>
        )}
        {mode === "login" || mode === "register" ? (
          <button
            type="button"
            className="link"
            onClick={() => {
              setMode(mode === "register" ? "login" : "register");
              setMessage("");
            }}
          >
            {mode === "register" ? "Already have an account? Sign in" : "New to MindTwinn? Create an account"}
          </button>
        ) : (
          <button
            type="button"
            className="link"
            onClick={() => {
              setMode("login");
              setMessage("");
              if (mode === "reset-password") window.history.replaceState({}, "", window.location.pathname);
            }}
          >
            Back to sign in
          </button>
        )}
      </form>
    </main>
  );
}

function Field({
  label,
  value,
  onChange,
  type = "text",
  required = false,
  placeholder,
  name,
  autoComplete,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  type?: string;
  required?: boolean;
  placeholder?: string;
  name?: string;
  autoComplete?: string;
}) {
  const id = useId();
  const [visible, setVisible] = useState(false);
  const isPassword = type === "password";

  return (
    <div className="field">
      <label htmlFor={id}><span>{label}</span></label>
      <div className={isPassword ? "password-field" : undefined}>
        <input
          id={id}
          name={name}
          autoComplete={autoComplete}
          type={isPassword && visible ? "text" : type}
          value={value}
          required={required}
          placeholder={placeholder}
          onChange={(event) => onChange(event.target.value)}
        />
        {isPassword && (
          <button
            type="button"
            className="password-visibility"
            aria-label={`${visible ? "Hide" : "Show"} ${label.toLowerCase()}`}
            aria-controls={id}
            onClick={() => setVisible(previous => !previous)}
          >
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6-10-6-10-6Z" />
              <circle cx="12" cy="12" r="2.5" />
              {visible && <path d="m3 3 18 18" />}
            </svg>
          </button>
        )}
      </div>
    </div>
  );
}

function Panel({
  title,
  action,
  children,
}: {
  title: string;
  action?: string | ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="panel">
      <div className="panel-head">
        <h3>{title}</h3>
        {action && (typeof action === "string" ? <span className="muted">{action}</span> : action)}
      </div>
      {children}
    </section>
  );
}

function Empty({ text }: { text: string }) {
  return <div className="empty">{text}</div>;
}

function Stat({ label, value, detail }: { label: string; value: string; detail: string }) {
  return (
    <div className="stat">
      <span>{label}</span>
      <b>{value}</b>
      <small>{detail}</small>
    </div>
  );
}

function Dashboard({
  data,
  journals,
  insights,
  recommendations,
  onNavigate,
}: {
  data: DashboardData | null;
  journals: JournalEntry[];
  insights: Insight[];
  recommendations: Recommendation[];
  onNavigate: (view: View) => void;
}) {
  const state = data?.current_digital_twin;
  const moodValues = [...(data?.recent_mood || [])].slice(0, 7).reverse();
  const maxMood = Math.max(...moodValues.map((entry) => entry.mood_score), 10);

  return (
    <>
      <div className="hero-grid">
        <div className="hero-card">
          <div>
            <span className="eyebrow">YOUR DIGITAL TWIN SNAPSHOT</span>
            <h2>
              {state?.dominant_emotions?.length
                ? `Predominantly experiencing ${state.dominant_emotions.slice(0, 2).join(" & ")}.`
                : "Your Digital Twin baseline is taking shape."}
            </h2>
            <p>
              MindTwinn calculates your wellness trajectory from actual recorded moods, sleep,
              activities, and reflections.
            </p>
          </div>
          <div className="hero-meta">
            <span>
              <b>{state?.mood_score != null ? state.mood_score.toFixed(1) : "--"}</b> mood avg
            </span>
            <span>
              <b>{state?.energy_score != null ? state.energy_score.toFixed(1) : "--"}</b> energy
            </span>
            <span>
              <b>{state?.stress_score != null ? state.stress_score.toFixed(1) : "--"}</b> stress
            </span>
            <span>
              <b>{state?.sleep_consistency != null ? `${Math.round(state.sleep_consistency * 100)}%` : "--"}</b> sleep consistency
            </span>
          </div>
        </div>
        <div className="orb-card">
          <div>
            <span className="eyebrow">CURRENT SIGNAL</span>
            <div className="orb">
              <span>{state?.mood_score != null ? state.mood_score.toFixed(1) : "--"}</span>
              <small>/ 10 mood</small>
            </div>
          </div>
          <div>
            <span className="eyebrow">PRIMARY EMOTIONS</span>
            <strong>{state?.dominant_emotions?.join(" · ") || "Establishing baseline"}</strong>
          </div>
        </div>
      </div>

      <div className="stats">
        <Stat
          label="Sleep 30d Average"
          value={data?.sleep_summary?.average_duration_hours ? `${data.sleep_summary.average_duration_hours}h` : "--"}
          detail={`${data?.sleep_summary?.total_entries || 0} nights logged`}
        />
        <Stat
          label="Reflections"
          value={String(journals.length)}
          detail="journal entries analyzed"
        />
        <Stat
          label="Active Habits"
          value={String(data?.habit_completion?.items?.length || 0)}
          detail="daily & weekly anchors"
        />
        <Stat
          label="Wellness Goals"
          value={String(data?.goal_progress?.length || 0)}
          detail={`${data?.goal_progress?.filter((g) => g.is_completed).length || 0} completed`}
        />
      </div>

      <Panel
        title="Mood Trajectory (Recent Check-ins)"
        action={
          <button className="text-button" onClick={() => onNavigate("mood")}>
            View all →
          </button>
        }
      >
        <div className="chart">
          {moodValues.length ? (
            moodValues.map((entry) => (
              <div className="chart-column" key={entry.id}>
                <div
                  className="bar"
                  style={{ height: `${(entry.mood_score / maxMood) * 100}%` }}
                  title={`${entry.mood_score}/10 on ${new Date(entry.created_at).toLocaleDateString()}`}
                />
                <small>
                  {new Date(entry.created_at).toLocaleDateString(undefined, { weekday: "short" })}
                </small>
              </div>
            ))
          ) : (
            <Empty text="Log your first mood check-in to visualize your trend." />
          )}
        </div>
      </Panel>

      <div className="two-col">
        <Panel
          title="Recent Reflections"
          action={
            <button className="text-button" onClick={() => onNavigate("journal")}>
              Open journal →
            </button>
          }
        >
          {journals.slice(0, 3).map((j) => (
            <article className="list-row" key={j.id}>
              <div className="date-dot" />
              <div>
                <strong>{j.title || "Untitled reflection"}</strong>
                <p>
                  {j.content.slice(0, 95)}
                  {j.content.length > 95 ? "..." : ""}
                </p>
              </div>
              <time>{new Date(j.created_at).toLocaleDateString()}</time>
            </article>
          ))}
          {!journals.length && <Empty text="No reflections written yet. Start by capturing your thoughts." />}
        </Panel>

        <Panel
          title="Personalized Insights & Guidance"
          action={
            <button className="text-button" onClick={() => onNavigate("twin")}>
              Digital Twin →
            </button>
          }
        >
          {insights.slice(0, 2).map((i) => (
            <article className="insight-row" key={i.id}>
              <span>✦</span>
              <div>
                <strong>{i.title}</strong>
                <p>{i.description}</p>
              </div>
            </article>
          ))}
          {recommendations.slice(0, 2).map((r) => (
            <article className="insight-row" key={r.id}>
              <span>💡</span>
              <div>
                <strong>{r.recommendation}</strong>
                <p>{r.reason}</p>
              </div>
            </article>
          ))}
          {!insights.length && !recommendations.length && (
            <Empty text="Your Digital Twin will generate explainable patterns as you log entries." />
          )}
        </Panel>
      </div>
    </>
  );
}

function Journal({
  entries,
  refresh,
}: {
  entries: JournalEntry[];
  refresh: () => Promise<void>;
}) {
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [tags, setTags] = useState("");
  const [query, setQuery] = useState("");
  const [privateEntry, setPrivateEntry] = useState(true);
  const [editing, setEditing] = useState<JournalEntry | null>(null);
  const [displayed, setDisplayed] = useState(entries);
  const [saving, setSaving] = useState(false);
  const [errorNotice, setErrorNotice] = useState("");

  useEffect(() => setDisplayed(entries), [entries]);

  const save = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setErrorNotice("");
    try {
      const payload = {
        title: title.trim() || undefined,
        content: content.trim(),
        tags: tags.split(",").map((tag) => tag.trim()).filter(Boolean),
        is_private: privateEntry,
      };
      if (editing) {
        await api.updateJournal(editing.id, payload);
      } else {
        await api.createJournal(payload);
      }
      setTitle("");
      setContent("");
      setTags("");
      setEditing(null);
      await refresh();
    } catch (err) {
      setErrorNotice(errorText(err));
    } finally {
      setSaving(false);
    }
  };

  const search = async (value: string) => {
    setQuery(value);
    if (value.trim()) {
      try {
        const result = await api.searchJournals(value);
        setDisplayed(result);
      } catch {
        // fallback to client-side filter
        setDisplayed(entries.filter((e) => e.content.toLowerCase().includes(value.toLowerCase()) || (e.title || "").toLowerCase().includes(value.toLowerCase())));
      }
    } else {
      setDisplayed(entries);
    }
  };

  const edit = (entry: JournalEntry) => {
    setEditing(entry);
    setTitle(entry.title || "");
    setContent(entry.content);
    setTags(entry.tags.join(", "));
    setPrivateEntry(entry.is_private);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const remove = async (id: string) => {
    if (window.confirm("Permanently delete this journal reflection?")) {
      await api.deleteJournal(id);
      await refresh();
    }
  };

  return (
    <div className="two-col">
      <Panel title={editing ? "Edit Reflection" : "New Private Reflection"}>
        {errorNotice && <div className="alert">{errorNotice}</div>}
        <form onSubmit={save}>
          <Field label="Title (optional)" value={title} onChange={setTitle} placeholder="Brief subject..." />
          <label className="field">
            <span>What are you experiencing or noticing?</span>
            <textarea
              value={content}
              onChange={(event) => setContent(event.target.value)}
              required
              rows={8}
              placeholder="Write freely. MindTwinn screens entries gently for tone and patterns..."
            />
          </label>
          <Field label="Tags (comma-separated)" value={tags} onChange={setTags} placeholder="work, morning, calm, focus" />
          <label className="checkbox">
            <input
              type="checkbox"
              checked={privateEntry}
              onChange={(event) => setPrivateEntry(event.target.checked)}
            />
            Keep entry private
          </label>
          <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
            <button className="primary" disabled={saving || !content.trim()}>
              {saving ? "Saving..." : editing ? "Update Reflection" : "Save Reflection"}
            </button>
            {editing && (
              <button
                type="button"
                className="secondary"
                onClick={() => {
                  setEditing(null);
                  setTitle("");
                  setContent("");
                  setTags("");
                }}
              >
                Cancel
              </button>
            )}
          </div>
        </form>
      </Panel>

      <Panel title="Journal Archives" action={`${displayed.length} reflection${displayed.length !== 1 ? "s" : ""}`}>
        <label className="search">
          <span>Search reflections</span>
          <input
            value={query}
            onChange={(event) => void search(event.target.value)}
            placeholder="Search keywords or tags..."
          />
        </label>
        {displayed.map((entry) => {
          const sentiment = entry.sentiment_analysis;
          return (
            <article className="journal-entry" key={entry.id}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "8px" }}>
                <div>
                  <span className="eyebrow">
                    {new Date(entry.created_at).toLocaleString(undefined, {
                      dateStyle: "medium",
                      timeStyle: "short",
                    })}
                  </span>
                  <h3>{entry.title || "Untitled reflection"}</h3>
                </div>
                <div className="entry-actions">
                  <button className="text-button" onClick={() => edit(entry)}>Edit</button>
                  <button className="text-button danger" onClick={() => void remove(entry.id)}>Delete</button>
                </div>
              </div>
              <p>{entry.content}</p>
              {sentiment && sentiment.sentiment_label && (
                <div style={{ display: "flex", gap: "8px", alignItems: "center", marginTop: "8px", flexWrap: "wrap" }}>
                  <span className={`badge ${sentiment.sentiment_label}`}>
                    Tone: {sentiment.sentiment_label} ({sentiment.compound_score != null ? sentiment.compound_score.toFixed(2) : "--"})
                  </span>
                  {sentiment.emotions?.map((emo) => (
                    <span key={emo} className="tags">
                      <span>{emo}</span>
                    </span>
                  ))}
                </div>
              )}
              {entry.tags?.length > 0 && (
                <div className="tags">
                  {entry.tags.map((tag) => (
                    <span key={tag}>#{tag}</span>
                  ))}
                </div>
              )}
            </article>
          );
        })}
        {!displayed.length && <Empty text="No journal entries match your search." />}
      </Panel>
    </div>
  );
}

function Emotions({
  moods,
  emotions,
  refresh,
}: {
  moods: MoodEntry[];
  emotions: EmotionEntry[];
  refresh: () => Promise<void>;
}) {
  const [mood, setMood] = useState("7");
  const [energy, setEnergy] = useState("7");
  const [stress, setStress] = useState("3");
  const [selectedEmotion, setSelectedEmotion] = useState("calm");
  const [intensity, setIntensity] = useState("6");
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);

  const save = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    try {
      await Promise.all([
        api.logMood({
          mood_score: Number(mood),
          energy_level: Number(energy),
          stress_level: Number(stress),
          note: note.trim() || undefined,
        }),
        api.createEmotion({
          label: selectedEmotion,
          intensity: Number(intensity),
          note: note.trim() || undefined,
        }),
      ]);
      setNote("");
      await refresh();
    } finally {
      setSaving(false);
    }
  };

  const removeMood = async (id: string) => {
    if (window.confirm("Delete this mood record?")) {
      await api.deleteMood(id);
      await refresh();
    }
  };

  const removeEmotion = async (id: string) => {
    if (window.confirm("Delete this emotion record?")) {
      await api.deleteEmotion(id);
      await refresh();
    }
  };

  return (
    <div className="two-col">
      <Panel title="Daily Emotion & Mood Check-in">
        <form onSubmit={save}>
          <span className="eyebrow" style={{ marginBottom: "8px" }}>Primary Feeling</span>
          <div className="emotion-picker">
            {[
              "happy", "calm", "neutral", "grateful", "motivated",
              "tired", "anxious", "sad", "stressed", "overwhelmed"
            ].map((label) => (
              <button
                type="button"
                className={selectedEmotion === label ? "selected" : ""}
                key={label}
                onClick={() => setSelectedEmotion(label)}
              >
                {label}
              </button>
            ))}
          </div>

          {[
            ["Mood Score", mood, setMood, "1 (Lowest) to 10 (Highest)"],
            ["Energy Level", energy, setEnergy, "1 (Exhausted) to 10 (Vibrant)"],
            ["Stress Level", stress, setStress, "1 (Peaceful) to 10 (Elevated)"],
            ["Emotion Intensity", intensity, setIntensity, "1 (Mild) to 10 (Intense)"],
          ].map(([label, value, setter, desc]) => (
            <label className="range" key={label as string}>
              <span>
                {label as string} <b>{value as string} / 10</b>
              </span>
              <small className="muted">{desc as string}</small>
              <input
                type="range"
                min="1"
                max="10"
                value={value as string}
                onChange={(event) => (setter as (v: string) => void)(event.target.value)}
              />
            </label>
          ))}

          <Field
            label="Context Note (Optional)"
            value={note}
            onChange={setNote}
            placeholder="What contributed to this state?"
          />
          <button className="primary" disabled={saving}>
            {saving ? "Saving check-in..." : "Save Daily Check-in"}
          </button>
        </form>
      </Panel>

      <div>
        <Panel title="Recent Mood Check-ins" action={`${moods.length} logged`}>
          {moods.slice(0, 6).map((entry) => (
            <div className="metric-row" key={entry.id}>
              <div>
                <strong>
                  {new Date(entry.created_at).toLocaleDateString(undefined, {
                    month: "short",
                    day: "numeric",
                    weekday: "short",
                  })}
                </strong>
                {entry.note && <p className="muted" style={{ margin: "2px 0 0", fontSize: "11px" }}>{entry.note}</p>}
              </div>
              <b>{entry.mood_score}/10</b>
              <small>
                energy {entry.energy_level || "--"} · stress {entry.stress_level || "--"}
              </small>
              <button className="text-button danger" onClick={() => void removeMood(entry.id)}>×</button>
            </div>
          ))}
          {!moods.length && <Empty text="No mood check-ins recorded yet." />}
        </Panel>

        <Panel title="Emotion Check-ins" action={`${emotions.length} logged`}>
          {emotions.slice(0, 6).map((entry) => (
            <div className="metric-row" key={entry.id}>
              <div>
                <strong style={{ textTransform: "capitalize" }}>{entry.label}</strong>
                <small className="muted">intensity {entry.intensity}/10</small>
              </div>
              <time>{new Date(entry.created_at).toLocaleDateString()}</time>
              <button className="text-button danger" onClick={() => void removeEmotion(entry.id)}>×</button>
            </div>
          ))}
          {!emotions.length && <Empty text="No emotion tags recorded yet." />}
        </Panel>
      </div>
    </div>
  );
}

function SleepView({
  entries,
  summary,
  refresh,
}: {
  entries: SleepEntry[];
  summary: SleepSummary | null;
  refresh: () => Promise<void>;
}) {
  const [duration, setDuration] = useState("7.5");
  const [quality, setQuality] = useState("8");
  const [bedtime, setBedtime] = useState(new Date(Date.now() - 8 * 3600000).toISOString().slice(0, 16));
  const [wakeTime, setWakeTime] = useState(new Date().toISOString().slice(0, 16));
  const [interruptions, setInterruptions] = useState("0");
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);

  const save = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    try {
      await api.createSleep({
        sleep_duration_hours: Number(duration),
        sleep_quality: Number(quality),
        bedtime,
        wake_time: wakeTime,
        interruptions: Number(interruptions),
        note: note.trim() || undefined,
      });
      setNote("");
      await refresh();
    } finally {
      setSaving(false);
    }
  };

  const remove = async (id: string) => {
    if (window.confirm("Delete this sleep record?")) {
      await api.deleteSleep(id);
      await refresh();
    }
  };

  return (
    <div className="two-col">
      <Panel title="Log Sleep Record">
        <form onSubmit={save}>
          <Field
            label="Sleep Duration (Hours)"
            type="number"
            value={duration}
            onChange={setDuration}
            required
          />
          <label className="range">
            <span>Sleep Quality <b>{quality} / 10</b></span>
            <input
              type="range"
              min="1"
              max="10"
              value={quality}
              onChange={(e) => setQuality(e.target.value)}
            />
          </label>
          <Field
            label="Bedtime"
            type="datetime-local"
            value={bedtime}
            onChange={setBedtime}
            required
          />
          <Field
            label="Wake-up Time"
            type="datetime-local"
            value={wakeTime}
            onChange={setWakeTime}
            required
          />
          <Field
            label="Awakenings / Interruptions"
            type="number"
            value={interruptions}
            onChange={setInterruptions}
          />
          <Field
            label="Sleep Context Notes"
            value={note}
            onChange={setNote}
            placeholder="Room temp, caffeine cutoff, dreams..."
          />
          <button className="primary" disabled={saving}>
            {saving ? "Logging sleep..." : "Log Sleep"}
          </button>
        </form>
      </Panel>

      <div>
        <Panel title="Sleep 30-Day Metrics">
          <div className="stats" style={{ margin: "0 0 16px" }}>
            <Stat
              label="Avg Duration"
              value={summary?.average_duration_hours ? `${summary.average_duration_hours}h` : "--"}
              detail="recorded nights"
            />
            <Stat
              label="Avg Quality"
              value={summary?.average_quality ? `${summary.average_quality}/10` : "--"}
              detail="restfulness"
            />
            <Stat
              label="Nights Logged"
              value={String(summary?.total_entries || 0)}
              detail="last 30 days"
            />
            <Stat
              label="Avg Interruptions"
              value={summary?.average_interruptions != null ? String(summary.average_interruptions) : "--"}
              detail="per night"
            />
          </div>
        </Panel>

        <Panel title="Recent Sleep History" action={`${entries.length} records`}>
          {entries.slice(0, 8).map((s) => (
            <div className="metric-row" key={s.id}>
              <div>
                <strong>{s.sleep_duration_hours} hours</strong>
                <small className="muted">
                  quality {s.sleep_quality}/10 · {s.interruptions || 0} wakeups
                </small>
                {s.note && <p className="muted" style={{ margin: "2px 0 0", fontSize: "11px" }}>{s.note}</p>}
              </div>
              <time>{new Date(s.wake_time || s.created_at || "").toLocaleDateString()}</time>
              <button className="text-button danger" onClick={() => void remove(s.id)}>×</button>
            </div>
          ))}
          {!entries.length && <Empty text="No sleep records logged yet." />}
        </Panel>
      </div>
    </div>
  );
}

function HabitsAndActivities({
  habits,
  habitSummaries,
  activities,
  activitySummary,
  refresh,
}: {
  habits: Habit[];
  habitSummaries: HabitSummary[];
  activities: Activity[];
  activitySummary: ActivitySummaryItem[];
  refresh: () => Promise<void>;
}) {
  const [habitName, setHabitName] = useState("");
  const [habitFrequency, setHabitFrequency] = useState("daily");
  const [habitTarget, setHabitTarget] = useState("1");
  const [actType, setActType] = useState("");
  const [actCategory, setActCategory] = useState("cardio");
  const [actMinutes, setActMinutes] = useState("30");
  const [actIntensity, setActIntensity] = useState("6");
  const [actNote, setActNote] = useState("");
  const [saving, setSaving] = useState(false);

  const addHabit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.createHabit({
        name: habitName.trim(),
        target_frequency: habitFrequency,
        target_count: Number(habitTarget),
      });
      setHabitName("");
      await refresh();
    } finally {
      setSaving(false);
    }
  };

  const logHabitToday = async (id: string) => {
    await api.logHabit(id, { completed: true, logged_on: new Date().toISOString().slice(0, 10) });
    await refresh();
  };

  const removeHabit = async (id: string) => {
    if (window.confirm("Delete this habit and its history?")) {
      await api.deleteHabit(id);
      await refresh();
    }
  };

  const addActivity = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.createActivity({
        activity_type: actType.trim(),
        category: actCategory,
        duration_minutes: Number(actMinutes),
        intensity: Number(actIntensity),
        occurred_at: new Date().toISOString(),
        note: actNote.trim() || undefined,
      });
      setActType("");
      setActNote("");
      await refresh();
    } finally {
      setSaving(false);
    }
  };

  const removeActivity = async (id: string) => {
    if (window.confirm("Delete this activity record?")) {
      await api.deleteActivity(id);
      await refresh();
    }
  };

  return (
    <div className="two-col">
      <div>
        <Panel title="Habit Consistency Anchors">
          <form onSubmit={addHabit}>
            <Field label="Habit Name" value={habitName} onChange={setHabitName} required placeholder="e.g. 10m Meditation, Morning Water" />
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px" }}>
              <label className="field">
                <span>Frequency</span>
                <select value={habitFrequency} onChange={(e) => setHabitFrequency(e.target.value)}>
                  <option value="daily">Daily</option>
                  <option value="weekly">Weekly</option>
                  <option value="monthly">Monthly</option>
                </select>
              </label>
              <Field label="Target Times" type="number" value={habitTarget} onChange={setHabitTarget} required />
            </div>
            <button className="primary" disabled={saving || !habitName.trim()}>
              Add Habit
            </button>
          </form>

          <h4 style={{ marginTop: "24px" }}>Active Habits</h4>
          {habits.map((h) => {
            const summary = habitSummaries.find((s) => s.habit_id === h.id);
            return (
              <div className="metric-row" key={h.id}>
                <div>
                  <strong>{h.name}</strong>
                  <small className="muted">
                    {h.target_frequency} (target {h.target_count}) · streak {summary?.streak || 0}d
                  </small>
                </div>
                <button className="primary" style={{ padding: "6px 12px", fontSize: "11px" }} onClick={() => void logHabitToday(h.id)}>
                  Log Today ✓
                </button>
                <button className="text-button danger" onClick={() => void removeHabit(h.id)}>×</button>
              </div>
            );
          })}
          {!habits.length && <Empty text="No habits created yet. Set a recurring goal." />}
        </Panel>
      </div>

      <div>
        <Panel title="Log Physical / Mindful Activity">
          <form onSubmit={addActivity}>
            <Field label="Activity" value={actType} onChange={setActType} required placeholder="e.g. Brisk Walk, Yoga Flow, Strength" />
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px" }}>
              <label className="field">
                <span>Category</span>
                <select value={actCategory} onChange={(e) => setActCategory(e.target.value)}>
                  <option value="cardio">Cardio / Endurance</option>
                  <option value="strength">Strength / Resistance</option>
                  <option value="flexibility">Yoga / Flexibility</option>
                  <option value="mindful">Meditation / Mindful</option>
                  <option value="walking">Walking / Outdoor</option>
                  <option value="sports">Recreational Sports</option>
                  <option value="general">General Activity</option>
                </select>
              </label>
              <Field label="Duration (Minutes)" type="number" value={actMinutes} onChange={setActMinutes} required />
            </div>
            <label className="range">
              <span>Intensity <b>{actIntensity} / 10</b></span>
              <input
                type="range"
                min="1"
                max="10"
                value={actIntensity}
                onChange={(e) => setActIntensity(e.target.value)}
              />
            </label>
            <Field label="Notes (Optional)" value={actNote} onChange={setActNote} placeholder="Outdoor trail, felt energized..." />
            <button className="primary" disabled={saving || !actType.trim()}>
              Log Activity
            </button>
          </form>

          {activitySummary.length > 0 && (
            <>
              <h4 style={{ marginTop: "24px" }}>30-Day Activity Breakdown</h4>
              <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", marginBottom: "14px" }}>
                {activitySummary.map((item) => (
                  <span className="tags" key={`${item.activity_type}-${item.category}`}>
                    <span>
                      {item.activity_type} ({item.total_minutes}m)
                    </span>
                  </span>
                ))}
              </div>
            </>
          )}

          <h4>Recent Activity History</h4>
          {activities.slice(0, 6).map((a) => (
            <div className="metric-row" key={a.id}>
              <div>
                <strong>{a.activity_type}</strong>
                <small className="muted">
                  {a.duration_minutes} min · {a.category} · intensity {a.intensity}/10
                </small>
              </div>
              <time>{new Date(a.occurred_at).toLocaleDateString()}</time>
              <button className="text-button danger" onClick={() => void removeActivity(a.id)}>×</button>
            </div>
          ))}
          {!activities.length && <Empty text="No activities logged yet." />}
        </Panel>
      </div>
    </div>
  );
}

function GoalsView({
  goals,
  refresh,
}: {
  goals: Goal[];
  refresh: () => Promise<void>;
}) {
  const [title, setTitle] = useState("");
  const [desc, setDesc] = useState("");
  const [target, setTarget] = useState("10");
  const [targetType, setTargetType] = useState("weekly");
  const [startDate, setStartDate] = useState(new Date().toISOString().slice(0, 10));
  const [endDate, setEndDate] = useState(
    new Date(Date.now() + 30 * 86400000).toISOString().slice(0, 10)
  );
  const [saving, setSaving] = useState(false);

  const addGoal = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.createGoal({
        title: title.trim(),
        description: desc.trim() || undefined,
        target_value: target.trim(),
        current_value: 0,
        target_type: targetType,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
      });
      setTitle("");
      setDesc("");
      await refresh();
    } finally {
      setSaving(false);
    }
  };

  const incrementGoal = async (goal: Goal) => {
    const nextVal = (goal.current_value || 0) + 1;
    const targetNum = parseFloat(goal.target_value) || 0;
    const isCompleted = targetNum > 0 ? nextVal >= targetNum : goal.is_completed;
    await api.updateGoal(goal.id, { current_value: nextVal, is_completed: isCompleted });
    await refresh();
  };

  const toggleComplete = async (goal: Goal) => {
    await api.updateGoal(goal.id, { is_completed: !goal.is_completed });
    await refresh();
  };

  const removeGoal = async (id: string) => {
    if (window.confirm("Delete this wellness goal?")) {
      await api.deleteGoal(id);
      await refresh();
    }
  };

  return (
    <div className="two-col">
      <Panel title="Set New Wellness Goal">
        <form onSubmit={addGoal}>
          <Field label="Goal Title" value={title} onChange={setTitle} required placeholder="e.g. Read 5 chapters, Run 20km, Sleep 8h" />
          <Field label="Description" value={desc} onChange={setDesc} placeholder="Why this matters to your rhythm..." />
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px" }}>
            <Field label="Target Numeric Value" value={target} onChange={setTarget} required />
            <label className="field">
              <span>Target Cadence</span>
              <select value={targetType} onChange={(e) => setTargetType(e.target.value)}>
                <option value="weekly">Weekly</option>
                <option value="monthly">Monthly</option>
                <option value="quarterly">Quarterly</option>
                <option value="yearly">Yearly</option>
              </select>
            </label>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px" }}>
            <Field label="Start Date" type="date" value={startDate} onChange={setStartDate} />
            <Field label="Target End Date" type="date" value={endDate} onChange={setEndDate} />
          </div>
          <button className="primary" disabled={saving || !title.trim()}>
            Create Goal
          </button>
        </form>
      </Panel>

      <Panel title="Personal Goals & Milestones" action={`${goals.length} total`}>
        {goals.map((g) => {
          const targetNum = parseFloat(g.target_value) || 1;
          const pct = Math.min(100, Math.round(((g.current_value || 0) / targetNum) * 100));
          return (
            <div
              key={g.id}
              style={{
                padding: "14px 0",
                borderBottom: "1px solid #edf0eb",
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
                <div>
                  <strong style={{ textDecoration: g.is_completed ? "line-through" : "none" }}>
                    {g.title}
                  </strong>
                  {g.description && <p className="muted" style={{ margin: "4px 0 0", fontSize: "12px" }}>{g.description}</p>}
                  <small className="muted">
                    {g.current_value} / {g.target_value} ({pct}%) · {g.target_type}
                    {g.end_date ? ` · by ${g.end_date}` : ""}
                  </small>
                </div>
                <div style={{ display: "flex", gap: "6px" }}>
                  <button className="secondary" style={{ padding: "4px 8px", fontSize: "11px" }} onClick={() => void incrementGoal(g)} title="Add 1 to progress">
                    +1
                  </button>
                  <button className="secondary" style={{ padding: "4px 8px", fontSize: "11px" }} onClick={() => void toggleComplete(g)}>
                    {g.is_completed ? "Reopen" : "Done ✓"}
                  </button>
                  <button className="text-button danger" onClick={() => void removeGoal(g.id)}>×</button>
                </div>
              </div>
              <div className="progress">
                <span style={{ width: `${pct}%`, background: g.is_completed ? "var(--green)" : "var(--orange)" }} />
              </div>
            </div>
          );
        })}
        {!goals.length && <Empty text="No goals in progress. Create your first wellness milestone." />}
      </Panel>
    </div>
  );
}

function Twin({
  profile,
  refresh,
}: {
  profile: DigitalTwinProfile | null;
  refresh: () => Promise<void>;
}) {
  const coverage = profile?.data_coverage;
  const measured = profile?.measured;
  const calculated = profile?.calculated;

  return (
    <div className="twin-page">
      <div className="twin-intro">
        <span className="eyebrow">CONTINUOUS DIGITAL TWIN SYNTHESIS</span>
        <h2>{profile?.state_summary || "Establishing initial behavioral baseline..."}</h2>
        <p>
          Your Digital Twin aggregates real entries across moods, sleep, reflections, and habits
          into an evolving behavioral representation. It distinguishes measured data, calculated
          trends, and AI-grounded observations.
        </p>
      </div>

      <div className="coverage-card">
        <div>
          <span className="eyebrow">DATA COVERAGE & CONFIDENCE</span>
          <h3 style={{ margin: "4px 0 2px" }}>
            Status: <span className={`badge ${coverage?.status || "insufficient_data"}`}>{coverage?.status?.replace("_", " ") || "Establishing"}</span>
          </h3>
          <p className="muted" style={{ margin: "0", fontSize: "12px" }}>
            Confidence score: {Math.round((coverage?.confidence_score || 0) * 100)}% · {coverage?.total_records || 0} total records logged across {coverage?.active_dimensions || 0} dimensions.
          </p>
        </div>
        <button className="secondary" onClick={() => void refresh()}>
          Recalculate Signals ↻
        </button>
      </div>

      <div className="twin-section-title">1. Measured Information (Your Raw Records)</div>
      <div className="stats" style={{ gridTemplateColumns: "repeat(4, 1fr)" }}>
        <Stat
          label="Reported Mood Average"
          value={measured?.average_mood != null ? `${measured.average_mood.toFixed(1)}/10` : "--"}
          detail={`${profile?.total_mood_checks_analyzed || 0} check-ins`}
        />
        <Stat
          label="Sleep Duration Average"
          value={measured?.average_sleep_hours != null ? `${measured.average_sleep_hours.toFixed(1)}h` : "--"}
          detail={`Quality ${measured?.average_sleep_quality != null ? measured.average_sleep_quality.toFixed(1) : "--"}/10`}
        />
        <Stat
          label="Physical Movement"
          value={measured?.total_activity_minutes != null ? `${measured.total_activity_minutes}m` : "0m"}
          detail="total recorded minutes"
        />
        <Stat
          label="Journal Reflections"
          value={String(measured?.journal_count || 0)}
          detail="analyzed texts"
        />
      </div>

      <div className="twin-section-title">2. Calculated Trends & Mathematical Correlations</div>
      <Panel title="Dimension Trends & Consistency">
        <div className="signal-grid">
          <div className="signal">
            <span>Mood Trajectory</span>
            <b style={{ textTransform: "capitalize" }}>{profile?.mood_trend?.replace("_", " ") || "--"}</b>
            <div className="progress">
              <span style={{ width: `${Math.min(100, (measured?.average_mood || 0) * 10)}%` }} />
            </div>
            <small className="muted">Volatility: {calculated?.mood_analysis?.mood_volatility != null ? calculated.mood_analysis.mood_volatility : "--"}</small>
          </div>
          <div className="signal">
            <span>Sleep Consistency</span>
            <b>{calculated?.sleep_consistency != null ? `${Math.round(calculated.sleep_consistency * 100)}%` : "--"}</b>
            <div className="progress">
              <span style={{ width: `${Math.round((calculated?.sleep_consistency || 0) * 100)}%` }} />
            </div>
            <small className="muted">Schedule stability across entries</small>
          </div>
          <div className="signal">
            <span>Habit Follow-Through</span>
            <b>{calculated?.habit_consistency != null ? `${Math.round(calculated.habit_consistency * 100)}%` : "--"}</b>
            <div className="progress">
              <span style={{ width: `${Math.round((calculated?.habit_consistency || 0) * 100)}%` }} />
            </div>
            <small className="muted">{measured?.completed_habit_logs || 0} completed logs</small>
          </div>
        </div>
      </Panel>

      {Boolean(calculated?.baseline_comparisons?.length) && (
        <Panel title="Compared with your personal baseline">
          <p className="muted">The last 14 days compared with the preceding 28 days.</p>
          <div className="relationship-grid">
            {calculated?.baseline_comparisons?.map(item => (
              <div className="relationship-card" key={item.label}>
                <strong>{item.label}</strong>
                <p>{item.change == null
                  ? `More logged days needed (${item.recent_days} recent, ${item.baseline_days} baseline).`
                  : `${item.recent_average} recently vs. ${item.baseline_average} at baseline (${item.recent_days} and ${item.baseline_days} logged days).`}</p>
              </div>
            ))}
          </div>
        </Panel>
      )}

      {Boolean(profile?.analytics_windows?.length) && (
        <Panel title="Wellness by time period">
          {profile?.analytics_windows?.map(window => (
            <details key={window.current.days}>
              <summary>{window.current.days} days ({window.current.start} to {window.current.end})</summary>
              <p className="muted">Compared with {window.previous.start} to {window.previous.end}.</p>
              <dl>{Object.entries(window.current.findings).map(([metric, finding]) => (
                <div key={metric}>
                  <dt>{metric.replace(/_/g, " ")}</dt>
                  <dd>{Array.isArray(finding.value) ? finding.value.join(", ") || "No recurring labels" : finding.value ?? "Insufficient data"}
                    {" · "}{finding.observations} recorded days ({Math.round(finding.coverage * 100)}%)
                    {window.changes[metric] != null && ` · change ${window.changes[metric]}`}
                    <p className="muted">{finding.interpretation} {finding.limitations}</p>
                  </dd>
                </div>
              ))}</dl>
            </details>
          ))}
        </Panel>
      )}

      <Panel title="Cross-Dimension Statistical Associations (Pearson r)">
        <p className="muted" style={{ margin: "0 0 14px", fontSize: "12px" }}>
          Notice: Statistical correlations indicate whether dimensions tend to move together in your data.
          Correlation never implies causation.
        </p>
        <div className="relationship-grid">
          {calculated?.relationships?.map((rel: CrossDimensionRelationship) => (
            <div className="relationship-card" key={rel.pair}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <strong>{rel.pair}</strong>
                <span className={`badge ${rel.status}`}>
                  {rel.correlation != null ? `r = ${rel.correlation > 0 ? "+" : ""}${rel.correlation.toFixed(2)}` : "Needs data"}
                </span>
              </div>
              <p>{rel.summary}</p>
            </div>
          ))}
          {!calculated?.relationships?.length && (
            <Empty text="Cross-dimension correlations will compute automatically when you log at least 5 paired records." />
          )}
        </div>
      </Panel>

      <div className="twin-section-title">3. AI-Assisted Interpretations & Pattern Recognition</div>
      <div className="two-col">
        <Panel title="Personalized Pattern Observations">
          {profile?.interpretations?.map((item, idx) => (
            <article className="insight-row" key={idx}>
              <span>✦</span>
              <div>
                <strong>{item.title}</strong>
                <p>{item.detail}</p>
                <small className="muted">Basis: {item.basis.replace("_", " ")} · Confidence: {Math.round(item.confidence * 100)}%</small>
              </div>
            </article>
          ))}
          {!profile?.interpretations?.length && (
            <Empty text="Keep logging records across several days to generate personalized observations." />
          )}
        </Panel>

        <Panel title="Historical Twin Evolution">
          {profile?.snapshots && profile.snapshots.length > 0 ? (
            profile.snapshots.slice(0, 6).map((snap: DigitalTwinSnapshot) => (
              <div className="metric-row" key={snap.id}>
                <div>
                  <strong>Snapshot on {new Date(snap.timestamp).toLocaleDateString()}</strong>
                  <small className="muted">
                    mood {snap.mood_score != null ? snap.mood_score.toFixed(1) : "--"} · stress {snap.stress_score != null ? snap.stress_score.toFixed(1) : "--"} · energy {snap.energy_score != null ? snap.energy_score.toFixed(1) : "--"}
                  </small>
                </div>
              </div>
            ))
          ) : (
            <Empty text="Twin history snapshots will save automatically as your records update." />
          )}
        </Panel>
      </div>

      <p className="muted" style={{ fontStyle: "italic", fontSize: "11px", marginTop: "16px" }}>
        {profile?.disclaimer}
      </p>
    </div>
  );
}

function Settings({
  user,
  refresh,
  onSignOut,
}: {
  user: User;
  refresh: () => Promise<void>;
  onSignOut: () => void;
}) {
  const [fullName, setFullName] = useState(user.full_name);
  const [timezone, setTimezone] = useState(user.timezone || "UTC");
  const [dob, setDob] = useState(user.date_of_birth || "");
  const [consentAI, setConsentAI] = useState(
    Boolean(user.wellness_preferences?.consent_ai_companion)
  );
  const [shareContext, setShareContext] = useState(
    Boolean(user.wellness_preferences?.share_context_with_companion)
  );

  const [currentPw, setCurrentPw] = useState("");
  const [newPw, setNewPw] = useState("");
  const [confirmPw, setConfirmPw] = useState("");
  const [profileMsg, setProfileMsg] = useState("");
  const [pwMsg, setPwMsg] = useState("");
  const [savingProfile, setSavingProfile] = useState(false);
  const [changingPw, setChangingPw] = useState(false);

  const saveProfile = async (e: FormEvent) => {
    e.preventDefault();
    setSavingProfile(true);
    setProfileMsg("");
    try {
      await api.updateUser({
        full_name: fullName.trim(),
        timezone,
        date_of_birth: dob || undefined,
        wellness_preferences: {
          ...user.wellness_preferences,
          consent_ai_companion: consentAI,
          share_context_with_companion: shareContext,
        },
      });
      setProfileMsg("Profile updated successfully.");
      await refresh();
    } catch (err) {
      setProfileMsg(errorText(err));
    } finally {
      setSavingProfile(false);
    }
  };

  const changePw = async (e: FormEvent) => {
    e.preventDefault();
    setChangingPw(true);
    setPwMsg("");
    if (newPw !== confirmPw) {
      setPwMsg("New passwords do not match.");
      setChangingPw(false);
      return;
    }
    try {
      await api.changePassword(currentPw, newPw);
      setPwMsg("Password changed successfully. Your session has been updated.");
      setCurrentPw("");
      setNewPw("");
      setConfirmPw("");
    } catch (err) {
      setPwMsg(errorText(err));
    } finally {
      setChangingPw(false);
    }
  };

  const exportData = async () => {
    try {
      const data = await api.exportData();
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `mindtwin_export_${user.email}_${new Date().toISOString().slice(0, 10)}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      alert("Failed to export data: " + errorText(err));
    }
  };

  const deleteAccount = async () => {
    if (
      window.confirm(
        "Are you absolutely sure? This will permanently delete your account, your Digital Twin, and all journal/mood/sleep records. This action cannot be undone."
      )
    ) {
      try {
        await api.deleteAccount();
        onSignOut();
      } catch (err) {
        alert("Failed to delete account: " + errorText(err));
      }
    }
  };

  return (
    <div className="two-col">
      <div>
        <Panel title="Personal Profile & Preferences">
          {profileMsg && <div className="alert">{profileMsg}</div>}
          <form onSubmit={saveProfile}>
            <Field label="Full Name" value={fullName} onChange={setFullName} required />
            <Field label="Account Email" value={user.email} onChange={() => undefined} placeholder={user.email} />
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px" }}>
              <Field label="Timezone" value={timezone} onChange={setTimezone} placeholder="UTC, America/New_York, etc." />
              <Field label="Date of Birth" type="date" value={dob} onChange={setDob} />
            </div>

            <h4 style={{ marginTop: "18px" }}>AI & Consent Settings</h4>
            <label className="checkbox">
              <input
                type="checkbox"
                checked={consentAI}
                onChange={(e) => setConsentAI(e.target.checked)}
              />
              Enable conversational AI interactions with Companion
            </label>
            <label className="checkbox">
              <input
                type="checkbox"
                checked={shareContext}
                onChange={(e) => setShareContext(e.target.checked)}
              />
              Allow Companion to reference recent wellness trends when prompted
            </label>

            <button className="primary" disabled={savingProfile}>
              {savingProfile ? "Saving..." : "Save Preferences"}
            </button>
          </form>
        </Panel>

        <Panel title="Change Password">
          {pwMsg && <div className="alert">{pwMsg}</div>}
          <form onSubmit={changePw}>
            <Field label="Current Password" type="password" value={currentPw} onChange={setCurrentPw} required />
            <Field label="New Password (min 8 chars)" type="password" value={newPw} onChange={setNewPw} required />
            <Field label="Confirm New Password" type="password" value={confirmPw} onChange={setConfirmPw} required />
            <button className="primary" disabled={changingPw}>
              {changingPw ? "Changing..." : "Change Password"}
            </button>
          </form>
        </Panel>
      </div>

      <div>
        <Panel title="Data Ownership & Portability">
          <p className="muted" style={{ fontSize: "13px", lineHeight: "1.6" }}>
            MindTwinn respects your privacy and data ownership. You can export your full personal history
            (including journal entries, mood check-ins, sleep records, habits, and Digital Twin history)
            as a structured JSON file at any time.
          </p>
          <button className="secondary" onClick={() => void exportData()}>
            Export All Data as JSON ⤓
          </button>
        </Panel>

        <Panel title="Account & Security Controls">
          <p className="muted" style={{ fontSize: "13px", lineHeight: "1.6" }}>
            Signing out will clear your session tokens on this device. Deleting your account will
            permanently purge all database records associated with your profile.
          </p>
          <div style={{ display: "flex", gap: "12px", marginTop: "14px" }}>
            <button className="secondary" onClick={onSignOut}>
              Sign Out
            </button>
            <button className="danger-button" onClick={() => void deleteAccount()}>
              Delete Account
            </button>
          </div>
        </Panel>

        <Panel title="Privacy & Health Notice">
          <p className="muted" style={{ fontSize: "12px", lineHeight: "1.6", margin: "0" }}>
            MindTwinn is designed for personal awareness, behavioral reflection, and habit tracking.
            It does not diagnose, treat, or prevent any clinical, psychiatric, or physiological conditions.
            If you are in distress or experiencing a medical emergency, please reach out to local healthcare
            services or a crisis helpline.
          </p>
        </Panel>
      </div>
    </div>
  );
}
