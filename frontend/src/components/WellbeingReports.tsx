import { FormEvent, useState } from "react";
import { api } from "../api/client";
import { WellbeingReport } from "../types";
import "./WellbeingReports.css";

export function WellbeingReports() {
  const [period, setPeriod] = useState<"weekly" | "monthly" | "custom">("weekly");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [includeThemes, setIncludeThemes] = useState(false);
  const [report, setReport] = useState<WellbeingReport | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [consent, setConsent] = useState(false);
  const [interpretation, setInterpretation] = useState("");
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState("");

  const load = async (event: FormEvent) => {
    event.preventDefault();
    setLoading(true);
    setError("");
    setReport(null);
    setConsent(false);
    setInterpretation("");
    setAiError("");
    try {
      setReport(await api.getWellbeingReport(period, start, end, includeThemes));
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Could not load your report.");
    } finally {
      setLoading(false);
    }
  };

  const interpret = async () => {
    if (!report || !consent) return;
    setAiError("");
    setAiLoading(true);
    setConsent(false);
    try {
      const result = await api.interpretWellbeingReport(report.start, report.end);
      setInterpretation(result.interpretation);
    } catch (failure) {
      setAiError(failure instanceof Error ? failure.message : "Could not interpret your report.");
    } finally {
      setAiLoading(false);
    }
  };

  const stats = report?.statistics;
  return <section className="panel wellbeing-report" aria-label="Wellbeing reports">
    <h2>Wellbeing reports</h2>
    <form className="wellbeing-report-controls" onSubmit={load}>
      <label>Range <select value={period} onChange={event => setPeriod(event.target.value as typeof period)}>
        <option value="weekly">Last 7 days</option>
        <option value="monthly">Last 30 days</option>
        <option value="custom">Custom dates</option>
      </select></label>
      {period === "custom" && <>
        <label>From <input type="date" required value={start} onChange={event => setStart(event.target.value)} /></label>
        <label>Through <input type="date" required min={start || undefined} value={end} onChange={event => setEnd(event.target.value)} /></label>
      </>}
      <label><input type="checkbox" checked={includeThemes} onChange={event => setIncludeThemes(event.target.checked)} />
        Include my journal tags in this report
      </label>
      <button className="primary" type="submit" disabled={loading || aiLoading}>{loading ? "Loading report..." : "View report"}</button>
    </form>
    {error && <p role="alert">{error}</p>}
    {report && stats && <>
      <button className="wellbeing-report-controls" type="button" onClick={() => window.print()}>Print or save as PDF</button>
      <h3>{report.start} to {report.end} (UTC)</h3>
      <p>{report.overview}</p>
      <h4>Recorded statistics</h4>
      <ul>
        <li>Mood: {stats.mood.entries} check-ins. Average mood {stats.mood.mood_average ?? "unavailable"}, stress {stats.mood.stress_average ?? "unavailable"}, energy {stats.mood.energy_average ?? "unavailable"}.</li>
        <li>Emotions: {stats.emotions.entries} check-ins{stats.emotions.labels.length > 0 && ` (${stats.emotions.labels.map(item => `${item.label}: ${item.entries}`).join(", ")})`}.</li>
        <li>Journal: {stats.journal.entries} entries across {stats.journal.days_logged} days.</li>
        <li>Sleep: {stats.sleep.entries} logs. Average duration {stats.sleep.hours_average ?? "unavailable"} hours. Average quality {stats.sleep.quality_average ?? "unavailable"}.</li>
        <li>Habits: {stats.habits.completed} of {stats.habits.entries} logged check-ins complete.
          {stats.habits.by_habit.length > 0 && <ul>{stats.habits.by_habit.map((habit, index) =>
            <li key={index}>{habit.name}: {habit.completed} of {habit.logs} complete</li>)}</ul>}
        </li>
        <li>Activity: {stats.activity.minutes} minutes across {stats.activity.days_logged} logged days.</li>
        <li>Goals: {stats.goals.currently_completed} of {stats.goals.entries} currently complete.
          {stats.goals.current_status.length > 0 && <ul>{stats.goals.current_status.map((goal, index) =>
            <li key={index}>{goal.title}: {goal.current} / {goal.target}{goal.completed && " (complete)"}</li>)}</ul>}
        </li>
      </ul>
      {report.goal_progression.length > 0 && <>
        <h4>Goal progress in this period</h4>
        <ul>{report.goal_progression.map((item, index) => <li key={index}>
          {item.title}: {item.first} on {item.first_date} to {item.last} on {item.last_date} ({item.updates} saved updates).
        </li>)}</ul>
      </>}
      <h4>Trends and data coverage</h4>
      <ul>{[...report.observations, ...report.warnings].map(item => <li key={item}>{item}</li>)}</ul>
      {report.journal_themes.length > 0 && <>
        <h4>Journal themes from your tags</h4>
        <ul>{report.journal_themes.map(item => <li key={item.label}>{item.label} ({item.entries} entries)</li>)}</ul>
      </>}
      {report.associations.length > 0 && <>
        <h4>Observed associations</h4>
        <ul>{report.associations.map(item => <li key={item.pair}>
          <strong>{item.pair}</strong> {item.summary}
          {Boolean(item.paired_dates?.length) && <details><summary>Paired record dates</summary><p>{item.paired_dates?.join(", ")}</p></details>}
        </li>)}</ul>
      </>}
      <h4>AI interpretation</h4>
      {report.observations.length === 0 ? <p>More logged days are needed for an interpretation.</p> : <div className="wellbeing-report-controls">
        <label><input type="checkbox" checked={consent} disabled={aiLoading} onChange={event => setConsent(event.target.checked)} />
          Share aggregate statistics with the configured AI provider.
        </label>
        <button type="button" disabled={!consent || aiLoading} onClick={() => void interpret()}>{aiLoading ? "Interpreting..." : "Generate interpretation"}</button>
      </div>}
      {interpretation && <p>{interpretation}</p>}
      {aiError && <p role="alert">{aiError}</p>}
      <h4>Suggestions based on your records</h4>
      <p>These suggestions are selected from curated guidance using the statistics above.</p>
      {report.suggestions.length === 0 && <p>Add more wellness records to get personalised suggestions.</p>}
      <ul>{report.suggestions.map(item => <li key={item.title}>
        <p>{item.basis} {item.suggestion}</p>
        <a href={item.url} target="_blank" rel="noreferrer">{item.title}</a>
        {item.attribution && <small> {item.attribution}</small>}
      </li>)}</ul>
    </>}
  </section>;
}
