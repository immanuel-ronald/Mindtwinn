"""Read-only tools selected from the current question and explicit sharing options."""
import re
from datetime import datetime, timedelta, timezone

from ai.wellness_knowledge import terms
from app.services.companion_memory import requested_period, retrieve_memory
from app.services.knowledge_index import retrieve_evidence
from app.services.twin_windows import wellness_windows
from app.services.wellbeing_report import build_report


SUMMARY_TERMS = terms("report overview summary summarize")
REPORT_TERMS = terms("week weekly month monthly period wellbeing wellness progress")
METRICS = {
    "mood": terms("mood stress feelings emotion emotions energy"),
    "sleep": terms("sleep bedtime rest"),
    "habits": terms("habit habits routine adherence"),
    "activity": terms("activity exercise movement"),
    "goals": terms("goal goals progress"),
}


def relevant_wellness(context, words):
    """Share broad counts for a broad question and excerpts only when they match."""
    key_topics = {
        "recent_mood_checkins": "mood", "recent_sleep": "sleep",
        "recent_activities": "activity", "active_habits": "habits", "recent_habit_logs": "habits",
        "goals": "goals",
    }
    selected = {key: context[key] for key, topic in key_topics.items() if words & METRICS[topic] and context.get(key)}
    if words & terms("twin trends patterns baseline overview summary report"):
        if context.get("digital_twin_summary"):
            selected["digital_twin_summary"] = context["digital_twin_summary"]
    if words & terms("journaling journal reflection diary"):
        excerpts = context.get("recent_journal_excerpts", [])
    else:
        excerpts = [record for record in context.get("recent_journal_excerpts", [])
                    if words & terms(" ".join(str(record.get(key) or "") for key in ("title", "excerpt")))]
    if excerpts:
        selected["recent_journal_excerpts"] = excerpts
    return selected


def retrieve_agent_context(db, user, conversation_id, request):
    words = terms(request.content)
    sources = retrieve_evidence(db, request.content)
    memory = retrieve_memory(db, user, conversation_id, request.content) if request.include_memory else []
    summary = None
    # A clear-memory cutoff also stops sharing analyses that may aggregate pre-cutoff records.
    _, period = requested_period(request.content)
    window_size = next((int(size) for size in re.findall(r"\b(7|30|90)[ -]+days?\b", request.content, re.IGNORECASE)), None)
    if window_size and period is None and user.ai_memory_cleared_at is None and (
        request.include_wellness_context or request.include_memory and user.ai_memory_enabled
    ):
        window = next(item for item in wellness_windows(db, user.id) if item["current"]["days"] == window_size)
        return sources, memory, window
    wants_summary = (words & SUMMARY_TERMS and words & REPORT_TERMS) or (period and words & terms("twin patterns trends"))
    permitted = request.include_wellness_context or (period and request.include_memory and user.ai_memory_enabled)
    if permitted and wants_summary and user.ai_memory_cleared_at is None:
        today = datetime.now(timezone.utc).date()
        if period:
            start, exclusive_end = period
            end = min(today, exclusive_end - timedelta(days=1))
            # Aggregate only a bounded period in a single provider turn.
            start = max(start, end - timedelta(days=365))
        else:
            end = today
            start = end - timedelta(days=29 if words & {"month", "monthly"} else 6)
        if start <= end:
            report = build_report(db, user.id, start, end)
            categories = [category for category, keywords in METRICS.items() if words & keywords]
            summary = {
                "start": start.isoformat(), "end": end.isoformat(),
                "statistics": {
                    category: {key: value for key, value in values.items() if not isinstance(value, (dict, list))}
                    for category, values in report["statistics"].items()
                    if not categories or category in categories
                },
            }
            if not categories:
                summary.update(
                    observations=report["observations"][:6], warnings=report["warnings"][:6],
                    associations=[{"pair": item["pair"], "correlation": item["correlation"], "paired_days": item["sample_size"]}
                                  for item in report["associations"][:4]],
                )
    return sources, memory, summary
