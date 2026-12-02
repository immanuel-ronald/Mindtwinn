from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import pearsonr


def _parse_dt(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str):
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            return None
    return None


def _safe_pearson(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 5 or len(xs) != len(ys):
        return None
    if len(set(xs)) < 2 or len(set(ys)) < 2:
        return None
    try:
        r_value, _ = pearsonr(xs, ys)
        if np.isnan(r_value):
            return None
        return round(float(r_value), 3)
    except Exception:
        return None


class BehaviorTrendAnalyzer:
    @staticmethod
    def calculate_mood_trends(mood_records: list[dict]) -> dict:
        if not mood_records:
            return {
                "rolling_avg_mood": None,
                "mood_volatility": None,
                "trend_direction": "insufficient_data",
                "sample_size": 0,
            }

        records = list(mood_records)
        if records and all(record.get("created_at") for record in records):
            records.sort(key=lambda record: _parse_dt(record["created_at"]) or datetime.min.replace(tzinfo=timezone.utc))

        df = pd.DataFrame(records)
        if "mood_score" not in df.columns or df.empty:
            return {
                "rolling_avg_mood": None,
                "mood_volatility": None,
                "trend_direction": "insufficient_data",
                "sample_size": 0,
            }

        scores = df["mood_score"].dropna().to_numpy(dtype=float)
        if len(scores) == 0:
            return {
                "rolling_avg_mood": None,
                "mood_volatility": None,
                "trend_direction": "insufficient_data",
                "sample_size": 0,
            }

        mean_score = float(np.mean(scores))
        std_dev = float(np.std(scores))

        if len(scores) >= 3:
            first_half = np.mean(scores[: len(scores) // 2])
            second_half = np.mean(scores[len(scores) // 2 :])
            diff = second_half - first_half
            if diff > 0.5:
                direction = "improving"
            elif diff < -0.5:
                direction = "declining"
            else:
                direction = "stable"
        else:
            direction = "insufficient_data" if len(scores) < 2 else "stable"

        return {
            "rolling_avg_mood": round(mean_score, 2),
            "mood_volatility": round(std_dev, 2),
            "trend_direction": direction,
            "sample_size": int(len(scores)),
        }

    @staticmethod
    def calculate_dimension_summary(values: list[float], higher_is_better: bool = True) -> dict:
        if not values:
            return {
                "average": None,
                "recent_average": None,
                "volatility": None,
                "trend_direction": "insufficient_data",
                "sample_size": 0,
            }

        arr = np.asarray(values, dtype=float)
        avg = round(float(np.mean(arr)), 2)
        volatility = round(float(np.std(arr)), 2)
        recent_avg = round(float(np.mean(arr[-min(7, len(arr)) :])), 2)

        if len(arr) < 3:
            direction = "insufficient_data"
        else:
            mid = len(arr) // 2
            earlier = float(np.mean(arr[:mid]))
            recent = float(np.mean(arr[mid:]))
            delta = recent - earlier
            if abs(delta) < 0.4:
                direction = "stable"
            elif (delta > 0 and higher_is_better) or (delta < 0 and not higher_is_better):
                direction = "improving"
            else:
                direction = "declining"

        return {
            "average": avg,
            "recent_average": recent_avg,
            "volatility": volatility,
            "trend_direction": direction,
            "sample_size": int(len(arr)),
        }

    @staticmethod
    def build_daily_series(
        moods: list[dict],
        sleeps: list[dict],
        activities: list[dict],
        journals: list[dict],
        habit_logs: list[dict],
        days: int = 30,
    ) -> list[dict]:
        """Aggregate user wellness records into chronological daily buckets."""
        now = datetime.now(timezone.utc)
        cutoff = (now - timedelta(days=days - 1)).date()

        buckets: dict[str, dict[str, Any]] = defaultdict(
            lambda: {
                "mood_scores": [],
                "energy_levels": [],
                "stress_levels": [],
                "sleep_hours": [],
                "sleep_qualities": [],
                "activity_minutes": 0,
                "activity_intensities": [],
                "journal_sentiments": [],
                "journal_count": 0,
                "habit_completed": 0,
                "habit_total": 0,
            }
        )

        for item in moods:
            dt = _parse_dt(item.get("created_at"))
            if dt and dt.date() >= cutoff:
                key = dt.date().isoformat()
                if item.get("mood_score") is not None:
                    buckets[key]["mood_scores"].append(float(item["mood_score"]))
                if item.get("energy_level") is not None:
                    buckets[key]["energy_levels"].append(float(item["energy_level"]))
                if item.get("stress_level") is not None:
                    buckets[key]["stress_levels"].append(float(item["stress_level"]))

        for item in sleeps:
            dt = _parse_dt(item.get("wake_time") or item.get("created_at"))
            if dt and dt.date() >= cutoff:
                key = dt.date().isoformat()
                if item.get("sleep_duration_hours") is not None:
                    buckets[key]["sleep_hours"].append(float(item["sleep_duration_hours"]))
                if item.get("sleep_quality") is not None:
                    buckets[key]["sleep_qualities"].append(float(item["sleep_quality"]))

        for item in activities:
            dt = _parse_dt(item.get("occurred_at") or item.get("created_at"))
            if dt and dt.date() >= cutoff:
                key = dt.date().isoformat()
                buckets[key]["activity_minutes"] += int(item.get("duration_minutes") or 0)
                if item.get("intensity") is not None:
                    buckets[key]["activity_intensities"].append(float(item["intensity"]))

        for item in journals:
            dt = _parse_dt(item.get("created_at"))
            if dt and dt.date() >= cutoff:
                key = dt.date().isoformat()
                buckets[key]["journal_count"] += 1
                sentiment = item.get("sentiment_analysis") or {}
                if isinstance(sentiment, dict) and sentiment.get("compound_score") is not None:
                    buckets[key]["journal_sentiments"].append(float(sentiment["compound_score"]))

        for item in habit_logs:
            logged_on = item.get("logged_on")
            day = None
            if isinstance(logged_on, str):
                try:
                    day = datetime.fromisoformat(logged_on).date()
                except ValueError:
                    day = None
            elif hasattr(logged_on, "isoformat"):
                day = logged_on
            if day and day >= cutoff:
                key = day.isoformat()
                buckets[key]["habit_total"] += 1
                if item.get("completed"):
                    buckets[key]["habit_completed"] += 1

        series = []
        for day_key in sorted(buckets.keys()):
            b = buckets[day_key]
            series.append(
                {
                    "date": day_key,
                    "mood_avg": round(float(np.mean(b["mood_scores"])), 2) if b["mood_scores"] else None,
                    "energy_avg": round(float(np.mean(b["energy_levels"])), 2) if b["energy_levels"] else None,
                    "stress_avg": round(float(np.mean(b["stress_levels"])), 2) if b["stress_levels"] else None,
                    "sleep_hours": round(float(np.mean(b["sleep_hours"])), 2) if b["sleep_hours"] else None,
                    "sleep_quality": round(float(np.mean(b["sleep_qualities"])), 2) if b["sleep_qualities"] else None,
                    "activity_minutes": b["activity_minutes"],
                    "journal_count": b["journal_count"],
                    "journal_sentiment": round(float(np.mean(b["journal_sentiments"])), 2) if b["journal_sentiments"] else None,
                    "habit_completion_rate": round(b["habit_completed"] / b["habit_total"], 2) if b["habit_total"] else None,
                }
            )
        return series

    @staticmethod
    def compute_cross_dimension_correlations(daily_series: list[dict]) -> list[dict]:
        """Compute non-causal Pearson correlations across paired daily wellness dimensions."""
        pairs = [
            ("sleep_hours", "mood_avg", "Sleep duration & mood"),
            ("sleep_quality", "mood_avg", "Sleep quality & mood"),
            ("sleep_hours", "energy_avg", "Sleep duration & energy"),
            ("activity_minutes", "mood_avg", "Activity minutes & mood"),
            ("activity_minutes", "stress_avg", "Activity minutes & stress"),
            ("habit_completion_rate", "mood_avg", "Habit completion & mood"),
            ("journal_sentiment", "mood_avg", "Journal tone & mood"),
        ]
        relationships = []
        for x_key, y_key, label in pairs:
            paired = [
                (float(row[x_key]), float(row[y_key]))
                for row in daily_series
                if row.get(x_key) is not None and row.get(y_key) is not None
            ]
            if len(paired) < 5:
                relationships.append(
                    {
                        "pair": label,
                        "dimensions": [x_key, y_key],
                        "correlation": None,
                        "sample_size": len(paired),
                        "status": "insufficient_data",
                        "summary": f"Need at least 5 paired days to examine {label.lower()} ({len(paired)} recorded).",
                    }
                )
                continue

            xs = [p[0] for p in paired]
            ys = [p[1] for p in paired]
            r = _safe_pearson(xs, ys)
            if r is None:
                status = "insufficient_variance"
                summary = f"Not enough variation across {len(paired)} paired days to assess {label.lower()}."
            else:
                abs_r = abs(r)
                strength = "strong" if abs_r >= 0.6 else "moderate" if abs_r >= 0.35 else "weak"
                direction = "positive" if r > 0 else "negative"
                status = "observed" if abs_r >= 0.35 else "weak_or_none"
                summary = (
                    f"Observed a {strength} {direction} statistical association (r = {r:+.2f}) "
                    f"across {len(paired)} paired days. Correlation does not prove causation."
                )
            relationships.append(
                {
                    "pair": label,
                    "dimensions": [x_key, y_key],
                    "correlation": r,
                    "sample_size": len(paired),
                    "status": status,
                    "summary": summary,
                }
            )
        return relationships
