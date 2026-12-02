class RecommendationEngine:
    @staticmethod
    def generate(
        twin,
        sleep_summary: dict,
        habit_completion: float,
        context: dict | None = None,
    ) -> list[dict]:
        """Generate grounded, non-medical recommendations based on Twin metrics and real user data."""
        recommendations = []
        ctx = context or {}
        mood_count = int(ctx.get("mood_count", 0))
        sleep_count = int(ctx.get("sleep_count", 0))
        activity_count = int(ctx.get("activity_count", 0))
        habit_count = int(ctx.get("habit_count", 0))
        goal_count = int(ctx.get("goal_count", 0))
        total_records = mood_count + sleep_count + activity_count + int(ctx.get("journal_count", 0))

        if total_records < 3:
            recommendations.append({
                "recommendation": "Continue logging a few mood, sleep, or journal check-ins over the next several days.",
                "reason": "MindTwinn needs at least a few recorded entries across days before identifying reliable personal patterns.",
                "priority": 2,
                "category": "onboarding",
                "evidence": f"total_records={total_records}",
            })
            return recommendations

        avg_sleep_hours = sleep_summary.get("average_duration_hours")
        if sleep_count >= 2 and twin.sleep_consistency is not None and twin.sleep_consistency < 0.72:
            recommendations.append({
                "recommendation": "Aim for a steadier bedtime and wake-up window across the week.",
                "reason": "Your recorded sleep durations vary notably across recent entries.",
                "priority": 4,
                "category": "sleep",
                "evidence": f"sleep_consistency={twin.sleep_consistency:.2f}, entries={sleep_count}",
            })
        elif sleep_count >= 2 and avg_sleep_hours is not None and avg_sleep_hours < 6.5:
            recommendations.append({
                "recommendation": "Consider protecting an extra 30 to 45 minutes of wind-down time before bed.",
                "reason": f"Your recorded sleep duration averages {avg_sleep_hours:.1f} hours over {sleep_count} entries.",
                "priority": 4,
                "category": "sleep",
                "evidence": f"avg_sleep_hours={avg_sleep_hours:.2f}",
            })

        if mood_count >= 2 and twin.stress_score is not None and twin.stress_score >= 6.8:
            recommendations.append({
                "recommendation": "Schedule a brief daily decompression or quiet recovery break.",
                "reason": f"Your recorded average stress score is elevated ({twin.stress_score:.1f}/10).",
                "priority": 5,
                "category": "stress",
                "evidence": f"average_stress={twin.stress_score:.2f}, mood_entries={mood_count}",
            })

        if ctx.get("mood_trend") == "declining" and mood_count >= 3:
            recommendations.append({
                "recommendation": "Use a short reflection or Companion check-in to explore what shifted on lower-mood days.",
                "reason": "Your recent mood check-ins show a downward shift compared with earlier entries.",
                "priority": 4,
                "category": "mood",
                "evidence": f"mood_trend=declining, mood_entries={mood_count}",
            })

        if habit_count > 0 and habit_completion < 0.5:
            recommendations.append({
                "recommendation": "Pick one small anchor habit and keep its daily target light enough to maintain consistently.",
                "reason": "Completed habit logs are currently below 50% of recorded habit check-ins.",
                "priority": 3,
                "category": "habits",
                "evidence": f"completion_rate={habit_completion:.2f}",
            })

        if activity_count < 2:
            recommendations.append({
                "recommendation": "Log even brief movement or restorative activities (such as a 15-minute walk).",
                "reason": "Recording activities helps your Digital Twin test whether movement relates to your energy and mood.",
                "priority": 2,
                "category": "activity",
                "evidence": f"activity_entries={activity_count}",
            })

        if twin.journaling_frequency is not None and twin.journaling_frequency < 3:
            recommendations.append({
                "recommendation": "Try a brief 3-sentence journal reflection two or three times this week.",
                "reason": "Your journal currently has fewer than three entries for tone and theme analysis.",
                "priority": 2,
                "category": "journaling",
                "evidence": f"journal_entries={twin.journaling_frequency:.0f}",
            })

        if goal_count > 0 and twin.goal_progress is not None and twin.goal_progress < 0.25:
            recommendations.append({
                "recommendation": "Break one active wellness goal into a smaller weekly milestone.",
                "reason": "Current logged progress toward your active goals is still in the early stage.",
                "priority": 3,
                "category": "goals",
                "evidence": f"goal_progress={twin.goal_progress:.2f}",
            })

        if not recommendations:
            recommendations.append({
                "recommendation": "Maintain your current check-in rhythm to keep longitudinal wellness trends clear.",
                "reason": "Your recent sleep, habit, and mood signals appear balanced across recorded entries.",
                "priority": 1,
                "category": "wellness",
                "evidence": f"total_records={total_records}",
            })

        return recommendations
