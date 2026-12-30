import {
  Activity,
  ActivitySummaryItem,
  CompanionConversation,
  CompanionMessage,
  CompanionSendResponse,
  CompanionStatus,
  CrossDimensionRelationship,
  DailySeriesItem,
  DashboardData,
  DigitalTwinProfile,
  WellbeingReport,
  DigitalTwinSnapshot,
  EmotionEntry,
  Goal,
  GoalProgress,
  Habit,
  HabitLog,
  HabitSummary,
  Insight,
  JournalEntry,
  MoodEntry,
  MoodStats,
  Recommendation,
  SleepEntry,
  SleepSummary,
  Token,
  User,
} from "../types";

const API_BASE_URL = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

class ApiClient {
  private storage = sessionStorage.getItem("access_token") ? sessionStorage : localStorage;
  private token: string | null = this.storage.getItem("access_token");
  private refreshToken: string | null = this.storage.getItem("refresh_token");
  private isRefreshing = false;

  setToken(token: string | null) {
    this.token = token;
    if (token) {
      this.storage.setItem("access_token", token);
    } else {
      this.storage.removeItem("access_token");
    }
  }

  setTokens(accessToken: string | null, refreshToken?: string | null) {
    this.setToken(accessToken);
    if (refreshToken !== undefined) {
      this.refreshToken = refreshToken;
      if (refreshToken) {
        this.storage.setItem("refresh_token", refreshToken);
      } else {
        this.storage.removeItem("refresh_token");
      }
    }
  }

  logout() {
    this.setTokens(null, null);
    for (const storage of [localStorage, sessionStorage]) {
      storage.removeItem("access_token");
      storage.removeItem("refresh_token");
    }
  }

  async signOut(): Promise<void> {
    try {
      await this.request<void>("/auth/logout", { method: "POST" });
    } finally {
      this.logout();
    }
  }

  getToken(): string | null {
    return this.token;
  }

  private async tryRefreshToken(): Promise<boolean> {
    const storedRefresh = this.storage.getItem("refresh_token");
    if (!storedRefresh || this.isRefreshing) {
      return false;
    }
    this.isRefreshing = true;
    try {
      const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: storedRefresh }),
      });
      if (!response.ok) {
        if (this.storage.getItem("refresh_token") === storedRefresh) this.setTokens(null, null);
        return false;
      }
      const data = await response.json();
      if (this.storage.getItem("refresh_token") !== storedRefresh) return false;
      if (data.access_token) {
        this.setTokens(data.access_token, data.refresh_token || storedRefresh);
        return true;
      }
      return false;
    } catch {
      return false;
    } finally {
      this.isRefreshing = false;
    }
  }

  private async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      ...(options.headers as Record<string, string>),
    };

    if (this.token) {
      headers["Authorization"] = `Bearer ${this.token}`;
    }

    let response: Response | undefined;
    const urlsToTry = [
      `${API_BASE_URL}${endpoint}`,
      API_BASE_URL.includes("localhost")
        ? `${API_BASE_URL.replace("localhost", "127.0.0.1")}${endpoint}`
        : `${API_BASE_URL.replace("127.0.0.1", "localhost")}${endpoint}`,
    ];

    for (const url of urlsToTry) {
      try {
        response = await fetch(url, { ...options, headers });
        if (response) break;
      } catch {
        // Try fallback host
      }
    }

    if (!response) {
      throw new Error(
        `Cannot connect to MindTwin backend at ${API_BASE_URL}. Please ensure the server is running (e.g. uvicorn app.main:app --port 8000).`
      );
    }

    if (!response.ok) {
      // If 401 and we have a refresh token, attempt silent refresh once
      if (response.status === 401 && endpoint !== "/auth/login" && endpoint !== "/auth/refresh") {
        const refreshed = await this.tryRefreshToken();
        if (refreshed && this.token) {
          headers["Authorization"] = `Bearer ${this.token}`;
          try {
            const retryRes = await fetch(`${API_BASE_URL}${endpoint}`, { ...options, headers });
            if (retryRes.ok) {
              if (retryRes.status === 204) return {} as T;
              return retryRes.json();
            }
          } catch {
            // fall through to standard error handling
          }
        }
        this.setTokens(null, null);
        window.dispatchEvent(new Event("mindtwin:unauthorized"));
      }
      const errorData = await response.json().catch(() => ({ detail: "Request failed" }));
      const detail = typeof errorData.detail === "string" ? errorData.detail : "Request failed. Please try again.";
      throw new Error(detail);
    }

    if (response.status === 204) {
      return {} as T;
    }

    return response.json();
  }

  // Auth Endpoints
  async signup(fullName: string, email: string, password: string): Promise<User> {
    return this.request<User>("/auth/signup", {
      method: "POST",
      body: JSON.stringify({ full_name: fullName, email, password }),
    });
  }

  async login(email: string, password: string, remember = false): Promise<Token> {
    const res = await this.request<Token>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    this.logout();
    this.storage = remember ? localStorage : sessionStorage;
    this.setTokens(res.access_token, res.refresh_token);
    return res;
  }

  async changePassword(currentPassword: string, newPassword: string): Promise<Token> {
    const res = await this.request<Token>("/auth/change-password", {
      method: "POST",
      body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
    });
    this.setTokens(res.access_token, res.refresh_token);
    return res;
  }

  async requestPasswordReset(email: string): Promise<{ message: string; dev_reset_token?: string; dev_reset_url?: string }> {
    return this.request<{ message: string; dev_reset_token?: string; dev_reset_url?: string }>("/auth/password-reset/request", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  }

  async confirmPasswordReset(token: string, newPassword: string): Promise<{ message: string }> {
    return this.request<{ message: string }>("/auth/password-reset/confirm", {
      method: "POST",
      body: JSON.stringify({ token, new_password: newPassword }),
    });
  }

  // User Profile & Settings
  async getMe(): Promise<User> {
    return this.request<User>("/users/me");
  }

  async updateUser(data: Partial<User>): Promise<User> {
    return this.request<User>("/users/me", {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  }

  async exportData(): Promise<Record<string, unknown>> {
    return this.request<Record<string, unknown>>("/users/me/export");
  }

  async deleteAccount(): Promise<void> {
    await this.request<void>("/users/me", { method: "DELETE" });
    this.logout();
  }

  // Dashboard & Analytics
  async getDashboard(): Promise<DashboardData> {
    return this.request<DashboardData>("/dashboard");
  }

  async getDigitalTwinProfile(): Promise<DigitalTwinProfile> {
    return this.request<DigitalTwinProfile>("/analytics/digital-twin");
  }

  async getTrends(days = 30): Promise<{ period_days: number; daily_series: DailySeriesItem[]; relationships: CrossDimensionRelationship[] }> {
    return this.request<{ period_days: number; daily_series: DailySeriesItem[]; relationships: CrossDimensionRelationship[] }>(`/analytics/trends?days=${days}`);
  }

  async getDigitalTwinSnapshots(limit = 20): Promise<DigitalTwinSnapshot[]> {
    return this.request<DigitalTwinSnapshot[]>(`/digital-twin/history?limit=${limit}`);
  }

  // Mood Endpoints
  async logMood(data: { mood_score: number; energy_level?: number; stress_level?: number; note?: string; tags?: string[] }): Promise<MoodEntry> {
    return this.request<MoodEntry>("/mood", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async listMoods(limit = 50): Promise<MoodEntry[]> {
    return this.request<MoodEntry[]>(`/mood?limit=${limit}`);
  }

  async updateMood(id: string, data: Partial<MoodEntry>): Promise<MoodEntry> {
    return this.request<MoodEntry>(`/mood/${id}`, {
      method: "PUT",
      body: JSON.stringify(data),
    });
  }

  async deleteMood(id: string): Promise<void> {
    await this.request<void>(`/mood/${id}`, { method: "DELETE" });
  }

  async getMoodStats(days = 30): Promise<MoodStats> {
    return this.request<MoodStats>(`/mood/stats?days=${days}`);
  }

  // Emotions Endpoints
  async listEmotions(limit = 50): Promise<EmotionEntry[]> {
    return this.request<EmotionEntry[]>(`/emotions?limit=${limit}`);
  }

  async createEmotion(data: { label: string; intensity: number; note?: string }): Promise<EmotionEntry> {
    return this.request<EmotionEntry>("/emotions", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async deleteEmotion(id: string): Promise<void> {
    await this.request<void>(`/emotions/${id}`, { method: "DELETE" });
  }

  // Journal Endpoints
  async createJournal(data: { title?: string; content: string; tags?: string[]; mood_entry_id?: string; is_private?: boolean }): Promise<JournalEntry> {
    return this.request<JournalEntry>("/journal", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async listJournals(): Promise<JournalEntry[]> {
    return this.request<JournalEntry[]>("/journal?limit=100");
  }

  async searchJournals(query: string, tag?: string): Promise<JournalEntry[]> {
    const params = new URLSearchParams();
    if (query) params.set("q", query);
    if (tag) params.set("tag", tag);
    params.set("limit", "50");
    return this.request<JournalEntry[]>(`/journal/search?${params.toString()}`);
  }

  async updateJournal(id: string, data: Partial<JournalEntry>): Promise<JournalEntry> {
    return this.request<JournalEntry>(`/journal/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  }

  async deleteJournal(id: string): Promise<void> {
    await this.request<void>(`/journal/${id}`, { method: "DELETE" });
  }

  // Sleep Endpoints
  async listSleep(limit = 50): Promise<SleepEntry[]> {
    return this.request<SleepEntry[]>(`/sleep?limit=${limit}`);
  }

  async createSleep(data: { sleep_duration_hours: number; sleep_quality: number; bedtime: string; wake_time: string; interruptions?: number; note?: string }): Promise<SleepEntry> {
    return this.request<SleepEntry>("/sleep", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async updateSleep(id: string, data: Partial<SleepEntry>): Promise<SleepEntry> {
    return this.request<SleepEntry>(`/sleep/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  }

  async deleteSleep(id: string): Promise<void> {
    await this.request<void>(`/sleep/${id}`, { method: "DELETE" });
  }

  async getSleepSummary(days = 30): Promise<SleepSummary> {
    return this.request<SleepSummary>(`/sleep/summary?days=${days}`);
  }

  // Habits Endpoints
  async listHabits(): Promise<Habit[]> {
    return this.request<Habit[]>("/habits?limit=50");
  }

  async createHabit(data: { name: string; description?: string; target_frequency: string; target_count: number }): Promise<Habit> {
    return this.request<Habit>("/habits", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async updateHabit(id: string, data: Partial<Habit>): Promise<Habit> {
    return this.request<Habit>(`/habits/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  }

  async deleteHabit(id: string): Promise<void> {
    await this.request<void>(`/habits/${id}`, { method: "DELETE" });
  }

  async logHabit(id: string, data: { completed: boolean; logged_on?: string; note?: string }): Promise<HabitLog> {
    return this.request<HabitLog>(`/habits/${id}/logs`, {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async getHabitSummary(): Promise<HabitSummary[]> {
    return this.request<HabitSummary[]>("/habits/summary");
  }

  // Activities Endpoints
  async listActivities(): Promise<Activity[]> {
    return this.request<Activity[]>("/activities?limit=50");
  }

  async createActivity(data: { activity_type: string; category?: string; duration_minutes: number; intensity: number; occurred_at: string; note?: string }): Promise<Activity> {
    return this.request<Activity>("/activities", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async updateActivity(id: string, data: Partial<Activity>): Promise<Activity> {
    return this.request<Activity>(`/activities/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  }

  async deleteActivity(id: string): Promise<void> {
    await this.request<void>(`/activities/${id}`, { method: "DELETE" });
  }

  async getActivitySummary(days = 30): Promise<ActivitySummaryItem[]> {
    return this.request<ActivitySummaryItem[]>(`/activities/summary?days=${days}`);
  }

  // Goals Endpoints
  async listGoals(): Promise<Goal[]> {
    return this.request<Goal[]>("/goals?limit=50");
  }

  async createGoal(data: { title: string; description?: string; target_value: string; current_value?: number; target_type?: string; start_date?: string; end_date?: string }): Promise<Goal> {
    return this.request<Goal>("/goals", {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async updateGoal(id: string, data: Partial<Goal>): Promise<Goal> {
    return this.request<Goal>(`/goals/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  }

  async deleteGoal(id: string): Promise<void> {
    await this.request<void>(`/goals/${id}`, { method: "DELETE" });
  }

  async getGoalProgress(): Promise<GoalProgress[]> {
    return this.request<GoalProgress[]>("/goals/progress");
  }

  // Insights & Recommendations
  async listInsights(): Promise<Insight[]> {
    return this.request<Insight[]>("/insights?limit=20");
  }

  async listRecommendations(): Promise<Recommendation[]> {
    return this.request<Recommendation[]>("/recommendations?limit=20");
  }

  // Companion AI Endpoints
  async getCompanionStatus(): Promise<CompanionStatus> {
    return this.request<CompanionStatus>("/companion/status");
  }

  async createCompanionConversation(title?: string): Promise<CompanionConversation> {
    return this.request<CompanionConversation>("/companion/conversations", {
      method: "POST",
      body: JSON.stringify(title ? { title } : {}),
    });
  }

  async listCompanionConversations(): Promise<CompanionConversation[]> {
    return this.request<CompanionConversation[]>("/companion/conversations");
  }

  async listCompanionMessages(conversationId: string, limit = 40, before?: string): Promise<CompanionMessage[]> {
    const query = new URLSearchParams({ limit: String(limit) });
    if (before) query.set("before", before);
    return this.request<CompanionMessage[]>(`/companion/conversations/${encodeURIComponent(conversationId)}/messages?${query}`);
  }

  async getCompanionMemory(): Promise<{ enabled: boolean }> {
    return this.request("/companion/memory");
  }

  async setCompanionMemory(enabled: boolean): Promise<{ enabled: boolean }> {
    return this.request("/companion/memory", { method: "PUT", body: JSON.stringify({ enabled }) });
  }

  async clearCompanionMemory(): Promise<void> {
    await this.request<void>("/companion/memory", { method: "DELETE" });
  }

  async listMemoryNotes(): Promise<{ id: string; content: string }[]> {
    return this.request("/companion/memory/notes");
  }

  async saveMemoryNote(content: string, id?: string): Promise<{ id: string; content: string }> {
    return this.request(id ? `/companion/memory/notes/${encodeURIComponent(id)}` : "/companion/memory/notes", {
      method: id ? "PUT" : "POST", body: JSON.stringify({ content }),
    });
  }

  async removeMemoryNote(id: string): Promise<void> {
    await this.request<void>(`/companion/memory/notes/${encodeURIComponent(id)}`, { method: "DELETE" });
  }

  async inspectMemory(query: string): Promise<Array<Record<string, string | number | boolean | null>>> {
    return this.request("/companion/memory/search", { method: "POST", body: JSON.stringify({ query }) });
  }

  async getWellbeingReport(period: "weekly" | "monthly" | "custom", start: string, end: string, includeJournalThemes = false): Promise<WellbeingReport> {
    const query = new URLSearchParams({ period, include_journal_themes: String(includeJournalThemes) });
    if (period === "custom") {
      query.set("start", start);
      query.set("end", end);
    }
    return this.request<WellbeingReport>(`/analytics/report?${query}`);
  }

  async interpretWellbeingReport(start: string, end: string): Promise<{ interpretation: string }> {
    return this.request("/analytics/report/interpretation", {
      method: "POST",
      body: JSON.stringify({ period: "custom", start, end, consent_to_ai_processing: true }),
    });
  }

  async sendCompanionMessage(
    conversationId: string,
    data: { content: string; consent_to_ai_processing: boolean; include_wellness_context: boolean; include_memory: boolean }
  ): Promise<CompanionSendResponse> {
    return this.request<CompanionSendResponse>(`/companion/conversations/${encodeURIComponent(conversationId)}/messages`, {
      method: "POST",
      body: JSON.stringify(data),
    });
  }

  async deleteCompanionConversation(conversationId: string): Promise<void> {
    await this.request<void>(`/companion/conversations/${encodeURIComponent(conversationId)}`, { method: "DELETE" });
  }
}

export const api = new ApiClient();
