from collections import Counter
from datetime import datetime, timedelta, timezone

from ai.sentiment import SentimentAnalyzer
from ai.trends import BehaviorTrendAnalyzer, _parse_dt


def _parse_numeric_target(value: str | None) -> float | None:
    if not value:
        return None
    cleaned = str(value).strip()
    try:
        parsed = float(cleaned)
        return parsed if parsed > 0 else None
    except ValueError:
        import re
        match = re.search(r"(\d+(?:\.\d+)?)", cleaned)
        if match:
            parsed = float(match.group(1))
            return parsed if parsed > 0 else None
        return None


class DigitalTwinSynthesizer:
    @classmethod
    def generate_profile(
        cls,
        user_name: str,
        mood_entries: list[dict],
        journal_entries: list[dict],
        emotion_entries: list[dict] | None = None,
        sleep_entries: list[dict] | None = None,
        activity_entries: list[dict] | None = None,
        habits: list[dict] | None = None,
        habit_logs: list[dict] | None = None,
        goals: list[dict] | None = None,
        snapshots: list[dict] | None = None,
    ) -> dict:
        emotion_entries = emotion_entries or []
        sleep_entries = sleep_entries or []
        activity_entries = activity_entries or []
        habits = habits or []
        habit_logs = habit_logs or []
        goals = goals or []
        snapshots = snapshots or []

        mood_analysis = BehaviorTrendAnalyzer.calculate_mood_trends(mood_entries)
        sorted_moods = sorted(
            mood_entries,
            key=lambda m: _parse_dt(m.get("created_at")) or datetime.min.replace(tzinfo=timezone.utc),
        )
        energy_values = [float(m["energy_level"]) for m in sorted_moods if m.get("energy_level") is not None]
        stress_values = [float(m["stress_level"]) for m in sorted_moods if m.get("stress_level") is not None]
        energy_trend = BehaviorTrendAnalyzer.calculate_dimension_summary(energy_values, higher_is_better=True)
        stress_trend = BehaviorTrendAnalyzer.calculate_dimension_summary(stress_values, higher_is_better=False)

        # Journal sentiment & emotion signals
        sentiment_scores: list[float] = []
        emotion_counter: Counter[str] = Counter()
        sorted_journals = sorted(
            journal_entries,
            key=lambda j: _parse_dt(j.get("created_at")) or datetime.min.replace(tzinfo=timezone.utc),
        )
        for journal in sorted_journals:
            stored = journal.get("sentiment_analysis")
            if isinstance(stored, dict) and stored.get("compound_score") is not None:
                sent_result = stored
            else:
                sent_result = SentimentAnalyzer.analyze_text(journal.get("content", ""))
            sentiment_scores.append(float(sent_result["compound_score"]))
            for emo in sent_result.get("emotions", []):
                emotion_counter[emo] += 1

        for emo_entry in emotion_entries:
            label = (emo_entry.get("label") or "").strip().lower()
            if label:
                emotion_counter[label] += 1

        avg_sentiment = round(sum(sentiment_scores) / len(sentiment_scores), 2) if sentiment_scores else 0.0
        sentiment_trend = BehaviorTrendAnalyzer.calculate_dimension_summary(sentiment_scores, higher_is_better=True)
        top_emotions = [label for label, _ in emotion_counter.most_common(5)]

        # Sleep metrics
        sorted_sleep = sorted(
            sleep_entries,
            key=lambda s: _parse_dt(s.get("wake_time") or s.get("created_at")) or datetime.min.replace(tzinfo=timezone.utc),
        )
        sleep_durations = [float(s["sleep_duration_hours"]) for s in sorted_sleep if s.get("sleep_duration_hours") is not None]
        sleep_qualities = [float(s["sleep_quality"]) for s in sorted_sleep if s.get("sleep_quality") is not None]
        sleep_duration_summary = BehaviorTrendAnalyzer.calculate_dimension_summary(sleep_durations, higher_is_better=True)
        sleep_quality_summary = BehaviorTrendAnalyzer.calculate_dimension_summary(sleep_qualities, higher_is_better=True)

        sleep_consistency = None
        if sleep_durations:
            avg_dur = sum(sleep_durations) / len(sleep_durations)
            deviation = sum(abs(d - avg_dur) for d in sleep_durations) / len(sleep_durations)
            sleep_consistency = round(max(0.0, min(1.0, 1.0 - (deviation / max(avg_dur, 1.0)))), 2)

        # Activity metrics
        total_activity_minutes = sum(int(a.get("duration_minutes") or 0) for a in activity_entries)
        activity_categories: Counter[str] = Counter()
        for a in activity_entries:
            cat = (a.get("category") or a.get("activity_type") or "general").strip().lower()
            activity_categories[cat] += int(a.get("duration_minutes") or 0)
        activity_level = (
            round(
                sum(int(a.get("duration_minutes") or 0) * int(a.get("intensity") or 5) for a in activity_entries)
                / len(activity_entries),
                2,
            )
            if activity_entries
            else None
        )

        # Habits metrics
        active_habits = [h for h in habits if h.get("is_active", True)]
        completed_logs = sum(1 for log in habit_logs if log.get("completed"))
        habit_consistency = (
            round(min(1.0, completed_logs / len(habit_logs)), 2)
            if habit_logs
            else None
        )

        # Goals metrics
        goal_ratios: list[float] = []
        completed_goals = 0
        for g in goals:
            if g.get("is_completed"):
                completed_goals += 1
                goal_ratios.append(1.0)
                continue
            target_num = _parse_numeric_target(g.get("target_value"))
            if target_num:
                goal_ratios.append(min(max(float(g.get("current_value") or 0.0) / target_num, 0.0), 1.0))
        goal_progress = round(sum(goal_ratios) / len(goal_ratios), 2) if goal_ratios else None

        # Daily time-series & cross-dimension relationships
        daily_series = BehaviorTrendAnalyzer.build_daily_series(
            moods=sorted_moods,
            sleeps=sorted_sleep,
            activities=activity_entries,
            journals=sorted_journals,
            habit_logs=habit_logs,
            days=42,
        )
        today = datetime.now(timezone.utc).date()
        baseline_comparisons = BehaviorTrendAnalyzer.compare_personal_baseline(daily_series, today)
        cutoff = (today - timedelta(days=29)).isoformat()
        daily_series = [row for row in daily_series if row["date"] >= cutoff]
        relationships = BehaviorTrendAnalyzer.compute_cross_dimension_correlations(daily_series)

        # Weekday vs weekend mood observation when enough spread exists
        weekday_scores = []
        weekend_scores = []
        for m in sorted_moods:
            dt = _parse_dt(m.get("created_at"))
            if dt and m.get("mood_score") is not None:
                if dt.weekday() >= 5:
                    weekend_scores.append(float(m["mood_score"]))
                else:
                    weekday_scores.append(float(m["mood_score"]))

        # Data coverage & confidence
        counts = {
            "mood": len(mood_entries),
            "emotions": len(emotion_entries),
            "journals": len(journal_entries),
            "sleep": len(sleep_entries),
            "activities": len(activity_entries),
            "habits": len(active_habits),
            "habit_logs": len(habit_logs),
            "goals": len(goals),
        }
        total_signals = sum(counts.values())
        active_dimensions = sum(1 for k in ("mood", "journals", "sleep", "activities", "habit_logs") if counts[k] > 0)
        if total_signals < 4 or counts["mood"] < 2:
            coverage_status = "insufficient_data"
            confidence_score = round(min(0.35, total_signals * 0.08), 2)
        elif total_signals < 15 or active_dimensions < 3:
            coverage_status = "emerging"
            confidence_score = round(min(0.68, 0.35 + total_signals * 0.02), 2)
        else:
            coverage_status = "established"
            confidence_score = round(min(0.95, 0.65 + min(total_signals, 60) * 0.005), 2)

        avg_mood = mood_analysis.get("rolling_avg_mood")
        trend = mood_analysis.get("trend_direction", "insufficient_data")

        # Non-clinical interpretations
        interpretations: list[dict] = []
        if coverage_status == "insufficient_data":
            state_summary = (
                f"{user_name}'s Digital Twin is still gathering baseline data "
                f"({total_signals} record{'s' if total_signals != 1 else ''} logged so far)."
            )
            interpretations.append({
                "title": "Building your baseline",
                "detail": "Log at least 3 to 5 mood, sleep, and journal entries across different days so MindTwinn can detect meaningful personal trends.",
                "basis": "data_coverage",
                "confidence": confidence_score,
            })
        else:
            if avg_mood is not None and avg_mood >= 7.5:
                state_summary = f"{user_name}'s recorded check-ins show generally elevated mood scores ({avg_mood}/10) with a {trend.replace('_', ' ')} trajectory."
            elif avg_mood is not None and avg_mood >= 5.0:
                state_summary = f"{user_name}'s recorded check-ins show a moderate, steady mood baseline ({avg_mood}/10) with a {trend.replace('_', ' ')} trajectory."
            elif avg_mood is not None:
                state_summary = f"{user_name}'s recent check-ins show lower mood averages ({avg_mood}/10) alongside a {trend.replace('_', ' ')} trajectory."
            else:
                state_summary = f"{user_name}'s Digital Twin is establishing its initial behavioral baseline."

            if trend in ("improving", "declining"):
                interpretations.append({
                    "title": f"Mood trajectory is {trend}",
                    "detail": f"Across {counts['mood']} mood check-ins, later entries differ from earlier ones (volatility {mood_analysis.get('mood_volatility')}).",
                    "basis": "calculated_trend",
                    "confidence": confidence_score,
                })

            if sleep_consistency is not None and counts["sleep"] >= 3:
                if sleep_consistency >= 0.8:
                    interpretations.append({
                        "title": "Consistent sleep rhythm",
                        "detail": f"Your sleep duration consistency is {int(sleep_consistency * 100)}% across {counts['sleep']} recorded nights.",
                        "basis": "sleep_statistics",
                        "confidence": round(min(0.9, 0.45 + counts["sleep"] * 0.05), 2),
                    })
                elif sleep_consistency < 0.7:
                    interpretations.append({
                        "title": "Variable sleep schedule",
                        "detail": f"Sleep durations vary across your {counts['sleep']} logged nights (consistency {int(sleep_consistency * 100)}%).",
                        "basis": "sleep_statistics",
                        "confidence": round(min(0.9, 0.45 + counts["sleep"] * 0.05), 2),
                    })

            if len(weekday_scores) >= 3 and len(weekend_scores) >= 2:
                wd_avg = sum(weekday_scores) / len(weekday_scores)
                we_avg = sum(weekend_scores) / len(weekend_scores)
                if abs(we_avg - wd_avg) >= 0.8:
                    higher = "weekend" if we_avg > wd_avg else "weekday"
                    interpretations.append({
                        "title": f"Higher {higher} mood pattern",
                        "detail": f"Your {higher} check-ins average {max(we_avg, wd_avg):.1f}/10 compared with {min(we_avg, wd_avg):.1f}/10 on other days.",
                        "basis": "calendar_pattern",
                        "confidence": round(min(0.85, 0.4 + len(sorted_moods) * 0.03), 2),
                    })

            for rel in relationships:
                if rel["status"] == "observed":
                    interpretations.append({
                        "title": rel["pair"],
                        "detail": rel["summary"],
                        "basis": "correlation_analysis",
                        "confidence": round(min(0.88, 0.45 + rel["sample_size"] * 0.04), 2),
                    })

        # Historical snapshot comparison
        historical_changes = []
        if len(snapshots) >= 2:
            latest = snapshots[0]
            earliest = snapshots[-1]
            if latest.get("mood_score") is not None and earliest.get("mood_score") is not None:
                delta = round(float(latest["mood_score"]) - float(earliest["mood_score"]), 2)
                historical_changes.append({
                    "metric": "mood_score",
                    "previous": earliest["mood_score"],
                    "current": latest["mood_score"],
                    "delta": delta,
                })
            if latest.get("stress_score") is not None and earliest.get("stress_score") is not None:
                delta = round(float(latest["stress_score"]) - float(earliest["stress_score"]), 2)
                historical_changes.append({
                    "metric": "stress_score",
                    "previous": earliest["stress_score"],
                    "current": latest["stress_score"],
                    "delta": delta,
                })

        return {
            "user_name": user_name,
            "state_summary": state_summary,
            "overall_sentiment_score": avg_sentiment,
            "mood_trend": trend,
            "average_mood_score": avg_mood,
            "primary_emotions_detected": top_emotions,
            "total_journals_analyzed": len(journal_entries),
            "total_mood_checks_analyzed": len(mood_entries),
            "data_coverage": {
                "status": coverage_status,
                "confidence_score": confidence_score,
                "total_records": total_signals,
                "active_dimensions": active_dimensions,
                "counts": counts,
                "minimum_recommended_per_dimension": 5,
            },
            "measured": {
                "latest_mood": sorted_moods[-1] if sorted_moods else None,
                "average_mood": avg_mood,
                "average_energy": energy_trend["average"],
                "average_stress": stress_trend["average"],
                "average_sleep_hours": sleep_duration_summary["average"],
                "average_sleep_quality": sleep_quality_summary["average"],
                "total_activity_minutes": total_activity_minutes,
                "activity_minutes_by_category": dict(activity_categories),
                "active_habits_count": len(active_habits),
                "completed_habit_logs": completed_logs,
                "total_habit_logs": len(habit_logs),
                "goals_total": len(goals),
                "goals_completed": completed_goals,
                "journal_count": len(journal_entries),
            },
            "calculated": {
                "mood_analysis": mood_analysis,
                "energy_trend": energy_trend,
                "stress_trend": stress_trend,
                "sleep_duration_trend": sleep_duration_summary,
                "sleep_quality_trend": sleep_quality_summary,
                "sleep_consistency": sleep_consistency,
                "activity_load": activity_level,
                "habit_consistency": habit_consistency,
                "goal_progress": goal_progress,
                "sentiment_trend": sentiment_trend,
                "emotion_distribution": dict(emotion_counter.most_common(8)),
                "relationships": relationships,
                "baseline_comparisons": baseline_comparisons,
                "daily_series": daily_series,
                "historical_changes": historical_changes,
            },
            "interpretations": interpretations,
            "disclaimer": "All observations and patterns reflect self-reported entries and statistical associations. Correlation does not prove causation, and MindTwinn does not diagnose or treat medical conditions.",
        }
