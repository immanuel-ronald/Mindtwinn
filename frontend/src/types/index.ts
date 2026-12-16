export interface User {
  id: string;
  full_name: string;
  email: string;
  timezone?: string;
  date_of_birth?: string;
  wellness_preferences: {
    consent_ai_companion?: boolean;
    share_context_with_companion?: boolean;
    [key: string]: unknown;
  };
  notification_preferences: Record<string, unknown>;
}

export interface Token {
  access_token: string;
  token_type: string;
  refresh_token?: string;
}

export interface MoodEntry {
  id: string;
  user_id: string;
  mood_score: number;
  energy_level?: number;
  stress_level?: number;
  note?: string;
  tags: string[];
  created_at: string;
}

export interface MoodStats {
  total_entries: number;
  avg_mood_score?: number;
  avg_energy_level?: number;
  avg_stress_level?: number;
  period_days: number;
}

export interface EmotionEntry {
  id: string;
  user_id: string;
  label: string;
  intensity: number;
  note?: string;
  created_at: string;
}

export interface JournalEntry {
  id: string;
  user_id: string;
  title?: string;
  content: string;
  mood_entry_id?: string;
  tags: string[];
  is_private: boolean;
  sentiment_analysis?: {
    compound_score?: number;
    sentiment_label?: string;
    emotions?: string[];
    word_count?: number;
    signal_confidence?: string;
    disclaimer?: string;
  };
  created_at: string;
  updated_at: string;
}

export interface Habit {
  id: string;
  name: string;
  description?: string;
  target_frequency: string;
  target_count: number;
  is_active: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface HabitLog {
  id: string;
  habit_id: string;
  completed: boolean;
  logged_on: string;
  note?: string;
  created_at?: string;
}

export interface HabitSummary {
  habit_id: string;
  name: string;
  completion_rate: number;
  streak: number;
  weekly_performance: number;
  monthly_performance: number;
}

export interface SleepEntry {
  id: string;
  user_id?: string;
  sleep_duration_hours: number;
  sleep_quality: number;
  bedtime: string;
  wake_time: string;
  interruptions?: number;
  note?: string;
  created_at?: string;
}

export interface SleepSummary {
  total_entries: number;
  average_duration_hours?: number;
  average_quality?: number;
  average_interruptions?: number;
  period_days: number;
}

export interface Activity {
  id: string;
  user_id?: string;
  activity_type: string;
  category: string;
  duration_minutes: number;
  intensity: number;
  occurred_at: string;
  note?: string;
  created_at?: string;
}

export interface ActivitySummaryItem {
  activity_type: string;
  category: string;
  total_entries: number;
  total_minutes: number;
  avg_duration?: number;
  avg_intensity?: number;
}

export interface Goal {
  id: string;
  user_id?: string;
  title: string;
  description?: string;
  target_value: string;
  current_value: number;
  target_type: string;
  start_date?: string;
  end_date?: string;
  is_completed: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface GoalProgress {
  goal_id: string;
  title: string;
  progress: number;
  is_completed: boolean;
}

export interface Insight {
  id: string;
  title: string;
  description: string;
  category: string;
  confidence: number;
  evidence: Record<string, unknown>;
  created_at?: string;
}

export interface Recommendation {
  id: string;
  recommendation: string;
  reason: string;
  priority: number;
  category: string;
  evidence?: string;
  created_at?: string;
}

export interface DashboardData {
  current_digital_twin: {
    mood_score?: number;
    stress_score?: number;
    energy_score?: number;
    sleep_consistency?: number;
    habit_consistency?: number;
    goal_progress?: number;
    dominant_emotions: string[];
    metadata: Record<string, unknown>;
  };
  recent_mood: MoodEntry[];
  mood_trend: {
    sample_size: number;
    direction?: string;
    average?: number;
  };
  stress_trend: {
    sample_size: number;
    average?: number;
  };
  sleep_summary: SleepSummary;
  activity_summary: ActivitySummaryItem[];
  habit_completion: { items: HabitSummary[] };
  goal_progress: GoalProgress[];
  recent_journal_entries: JournalEntry[];
  latest_insights: Insight[];
  latest_recommendations: Recommendation[];
}

export interface DailySeriesItem {
  date: string;
  mood_avg: number | null;
  energy_avg: number | null;
  stress_avg: number | null;
  sleep_hours: number | null;
  sleep_quality: number | null;
  activity_minutes: number;
  journal_count: number;
  journal_sentiment: number | null;
  habit_completion_rate: number | null;
}

export interface CrossDimensionRelationship {
  pair: string;
  dimensions: [string, string];
  correlation: number | null;
  paired_dates?: string[];
  sample_size: number;
  status: "insufficient_data" | "insufficient_variance" | "observed" | "weak_or_none";
  summary: string;
}

export interface DigitalTwinSnapshot {
  id: string;
  timestamp: string;
  mood_score?: number;
  stress_score?: number;
  energy_score?: number;
  sleep_score?: number;
  activity_score?: number;
  habit_score?: number;
  emotional_distribution?: Record<string, unknown>;
}

export interface DigitalTwinProfile {
  analytics_windows?: {
    current: { start: string; end: string; days: number; findings: Record<string, {
      value: number | string[] | null; observations: number; coverage: number;
      interpretation: string; limitations: string;
    }> };
    previous: { start: string; end: string };
    changes: Record<string, number>;
  }[];

  user_name: string;
  state_summary: string;
  overall_sentiment_score: number;
  mood_trend: string;
  average_mood_score?: number;
  primary_emotions_detected: string[];
  total_journals_analyzed: number;
  total_mood_checks_analyzed: number;
  data_coverage: {
    status: "insufficient_data" | "emerging" | "established";
    confidence_score: number;
    total_records: number;
    active_dimensions: number;
    counts: Record<string, number>;
    minimum_recommended_per_dimension: number;
  };
  measured: {
    latest_mood?: MoodEntry;
    average_mood?: number;
    average_energy?: number;
    average_stress?: number;
    average_sleep_hours?: number;
    average_sleep_quality?: number;
    total_activity_minutes: number;
    activity_minutes_by_category: Record<string, number>;
    active_habits_count: number;
    completed_habit_logs: number;
    total_habit_logs: number;
    goals_total: number;
    goals_completed: number;
    journal_count: number;
  };
  calculated: {
    mood_analysis: {
      rolling_avg_mood?: number;
      mood_volatility?: number;
      trend_direction: string;
      sample_size: number;
    };
    energy_trend: { average?: number; recent_average?: number; trend_direction: string };
    stress_trend: { average?: number; recent_average?: number; trend_direction: string };
    sleep_duration_trend: { average?: number; recent_average?: number; trend_direction: string };
    sleep_quality_trend: { average?: number; recent_average?: number; trend_direction: string };
    sleep_consistency?: number;
    activity_load?: number;
    habit_consistency?: number;
    goal_progress?: number;
    sentiment_trend: { average?: number; trend_direction: string };
    emotion_distribution: Record<string, number>;
    baseline_comparisons?: Array<{
      label: string;
      recent_average: number | null;
      baseline_average: number | null;
      recent_days: number;
      baseline_days: number;
      change: number | null;
    }>;
    relationships: CrossDimensionRelationship[];
    daily_series: DailySeriesItem[];
    historical_changes: Array<{ metric: string; previous?: number; current?: number; delta?: number }>;
  };
  interpretations: Array<{
    title: string;
    detail: string;
    basis: string;
    confidence: number;
  }>;
  disclaimer: string;
  snapshots?: DigitalTwinSnapshot[];
}

export interface CompanionConversation {
  id: string;
  user_id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface CompanionMessage {
  id: string;
  conversation_id: string;
  user_id: string;
  role: "user" | "assistant";
  content: string;
  context_shared: boolean;
  created_at: string;
}

export interface CompanionSendResponse {
  user_message: CompanionMessage;
  assistant_message: CompanionMessage;
}

export interface CompanionStatus {
  configured: boolean;
  provider: string;
  model: string;
}

export interface WellbeingReport {
  overview: string;
  goal_progression: { title: string; first: number; last: number; first_date: string; last_date: string; updates: number }[];
  journal_themes: { label: string; entries: number }[];
  associations: CrossDimensionRelationship[];
  start: string;
  end: string;
  statistics: {
    mood: { entries: number; mood_average: number | null; stress_average: number | null; energy_average: number | null };
    emotions: { entries: number; labels: { label: string; entries: number }[] };
    journal: { entries: number; days_logged: number };
    sleep: { entries: number; hours_average: number | null; quality_average: number | null };
    habits: { entries: number; completed: number; by_habit: { name: string; logs: number; completed: number }[] };
    activity: { entries: number; minutes: number; days_logged: number };
    goals: { entries: number; currently_completed: number; current_status: { title: string; current: number; target: string; completed: boolean }[] };
  };
  observations: string[];
  warnings: string[];
  suggestions: { basis: string; suggestion: string; title: string; url: string; attribution: string }[];
}
