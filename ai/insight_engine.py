from statistics import mean


class InsightEngine:
    @staticmethod
    def generate(moods: list, sleeps: list, activities: list, journals: list | None = None, habit_logs: list | None = None) -> list[dict]:
        """Generate explainable, non-causal wellness insights from recorded user entries."""
        insights = []
        moods = sorted(moods, key=lambda item: item.created_at) if moods and hasattr(moods[0], "created_at") else list(moods)

        if len(moods) >= 3:
            scores = [item.mood_score for item in moods]
            midpoint = len(scores) // 2
            # Chronological order: scores[:midpoint] are earlier entries, scores[midpoint:] are recent entries
            earlier = mean(scores[:midpoint])
            recent = mean(scores[midpoint:])
            if recent - earlier >= 0.75:
                insights.append({
                    "title": "Mood improvement",
                    "description": "Your recent average mood is higher than your earlier entries. This reflects a pattern in your recorded data, not a medical conclusion.",
                    "category": "mood",
                    "confidence": round(min(0.95, 0.55 + len(moods) / 100), 2),
                    "evidence": {"sample_size": len(moods), "earlier_average": round(earlier, 2), "recent_average": round(recent, 2)},
                })
            elif earlier - recent >= 0.75:
                insights.append({
                    "title": "Mood change",
                    "description": "Your recent average mood is lower than your earlier entries. Reviewing the sleep, stress, and routine context around recent days may help.",
                    "category": "mood",
                    "confidence": round(min(0.9, 0.55 + len(moods) / 100), 2),
                    "evidence": {"sample_size": len(moods), "earlier_average": round(earlier, 2), "recent_average": round(recent, 2)},
                })

            stress_scores = [item.stress_level for item in moods if getattr(item, "stress_level", None) is not None]
            if len(stress_scores) >= 4:
                s_mid = len(stress_scores) // 2
                s_earlier = mean(stress_scores[:s_mid])
                s_recent = mean(stress_scores[s_mid:])
                if s_recent - s_earlier >= 1.0:
                    insights.append({
                        "title": "Higher recent stress check-ins",
                        "description": "Your recent self-reported stress levels are higher than earlier check-ins. Consider noticing which days or demands coincided with this shift.",
                        "category": "stress",
                        "confidence": round(min(0.88, 0.5 + len(stress_scores) / 100), 2),
                        "evidence": {"sample_size": len(stress_scores), "earlier_average": round(s_earlier, 2), "recent_average": round(s_recent, 2)},
                    })

        if len(moods) >= 3 and len(sleeps) >= 3:
            sleep_by_date = {}
            for item in sleeps:
                dt = getattr(item, "wake_time", None) or getattr(item, "created_at", None)
                if dt:
                    sleep_by_date[dt.date()] = item
            paired = [(mood, sleep_by_date[mood.created_at.date()]) for mood in moods if mood.created_at.date() in sleep_by_date]
            long_sleep = [m.mood_score for m, s in paired if s.sleep_duration_hours >= 7]
            short_sleep = [m.mood_score for m, s in paired if s.sleep_duration_hours < 7]
            if long_sleep and short_sleep and mean(long_sleep) - mean(short_sleep) >= 0.75:
                insights.append({
                    "title": "Sleep and mood association",
                    "description": "Your records show higher average mood on entries paired with at least seven hours of sleep. This is an association, not proof of causation.",
                    "category": "sleep",
                    "confidence": round(min(0.9, 0.5 + len(paired) / 100), 2),
                    "evidence": {"sample_size": len(paired), "long_sleep_mood": round(mean(long_sleep), 2), "short_sleep_mood": round(mean(short_sleep), 2)},
                })

        if len(moods) >= 3 and len(activities) >= 3:
            activity_days = {item.occurred_at.date() for item in activities if getattr(item, "occurred_at", None)}
            active = [item.mood_score for item in moods if item.created_at.date() in activity_days]
            inactive = [item.mood_score for item in moods if item.created_at.date() not in activity_days]
            if active and inactive and mean(active) - mean(inactive) >= 0.75:
                insights.append({
                    "title": "Activity and mood association",
                    "description": "Your recorded mood is higher on days that include logged activity. This is an association in your data, not a causal or medical claim.",
                    "category": "activity",
                    "confidence": round(min(0.9, 0.5 + len(moods) / 100), 2),
                    "evidence": {"sample_size": len(moods), "active_average": round(mean(active), 2), "inactive_average": round(mean(inactive), 2)},
                })

        if journals and len(journals) >= 3:
            scores = [
                (j.sentiment_analysis or {}).get("compound_score")
                for j in sorted(journals, key=lambda item: item.created_at)
                if isinstance(j.sentiment_analysis, dict) and (j.sentiment_analysis or {}).get("compound_score") is not None
            ]
            if len(scores) >= 4:
                j_mid = len(scores) // 2
                j_earlier = mean(scores[:j_mid])
                j_recent = mean(scores[j_mid:])
                if j_recent - j_earlier >= 0.25:
                    insights.append({
                        "title": "Brighter tone in recent reflections",
                        "description": "Language tone in your recent journal entries appears more positive than earlier entries. This is a text-level heuristic, not a clinical assessment.",
                        "category": "journal",
                        "confidence": round(min(0.82, 0.45 + len(scores) / 100), 2),
                        "evidence": {"sample_size": len(scores), "earlier_tone": round(j_earlier, 2), "recent_tone": round(j_recent, 2)},
                    })

        if habit_logs and len(habit_logs) >= 5 and len(moods) >= 3:
            completed_days = {log.logged_on for log in habit_logs if getattr(log, "completed", False)}
            on_habit_days = [m.mood_score for m in moods if m.created_at.date() in completed_days]
            other_days = [m.mood_score for m in moods if m.created_at.date() not in completed_days]
            if on_habit_days and other_days and mean(on_habit_days) - mean(other_days) >= 0.75:
                insights.append({
                    "title": "Habit follow-through and mood",
                    "description": "Days with completed habit logs coincide with higher recorded mood scores in your history. This is an observed association, not causation.",
                    "category": "habits",
                    "confidence": round(min(0.85, 0.5 + len(moods) / 100), 2),
                    "evidence": {"sample_size": len(moods), "completed_day_mood": round(mean(on_habit_days), 2), "other_day_mood": round(mean(other_days), 2)},
                })

        return insights
