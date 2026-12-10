"""Small, curated corpus of original summaries with links to source material."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class WellnessSource:
    key: str
    title: str
    url: str
    keywords: str
    suggestion: str
    attribution: str = ""


NHS_ATTRIBUTION = "Contains public sector information licensed under the Open Government Licence v3.0."
NIMH = "https://www.nimh.nih.gov/health/topics/caring-for-your-mental-health"
SOURCES = (
    WellnessSource("stress", "WHO - Doing What Matters in Times of Stress",
        "https://www.who.int/publications/i/item/9789240003927",
        "stress stressed tense worry overwhelmed anxiety emotions emotional anger grounding coping",
        "During a stressful moment, try noticing what your feet are touching and then shift attention to a nearby sound or object."),
    WellnessSource("sleep", "NHS - Fall asleep faster and sleep better",
        "https://www.nhs.uk/every-mind-matters/mental-wellbeing-tips/how-to-fall-asleep-faster-and-sleep-better/",
        "sleep insomnia bedtime awake tired wake fatigue naps",
        "If your schedule allows, test a repeatable wind-down time and a consistent wake-up time for a week.", NHS_ATTRIBUTION),
    WellnessSource("habits", "Lally et al. (2010) - How are habits formed?",
        "https://doi.org/10.1002/ejsp.674",
        "habit habits streak routine consistency repeat procrastination goals",
        "Try attaching one small action to a cue that already happens most days, such as finishing breakfast. Formation time varies."),
    WellnessSource("mindfulness", "NHS - What is mindfulness?",
        "https://www.nhs.uk/every-mind-matters/mental-wellbeing-tips/what-is-mindfulness/",
        "mindfulness meditation mindful rumination breathing attention present",
        "If comfortable, pause and notice one ordinary sensation without trying to change it. Stop if the exercise feels unhelpful.", NHS_ATTRIBUTION),
    WellnessSource("activity", "WHO - Physical activity",
        "https://www.who.int/news-room/fact-sheets/detail/physical-activity",
        "activity exercise fitness walking workout movement sedentary steps",
        "Choose a brief period of movement you can comfortably do, such as walking or seated movement, and build gradually if it suits you."),
    WellnessSource("connection", "NIMH - Caring for Your Mental Health",
        NIMH, "social lonely loneliness friends relationship isolated support connection",
        "Consider one low-pressure check-in with someone you trust and tell them what kind of support would be helpful."),
    WellnessSource("coping", "NIMH - Caring for Your Mental Health",
        NIMH, "coping overwhelmed mood burnout relax exhausted priorities hobbies",
        "Choose one manageable priority and make time for a low-pressure activity you already find restorative."),
)
SOURCE_BY_KEY = {entry.key: entry for entry in SOURCES}


def terms(text: str) -> set[str]:
    return set(re.findall(r"[^\W_]{3,}", text.casefold()))


def retrieve_knowledge(query: str, limit: int = 3) -> list[WellnessSource]:
    words = terms(query)
    scored = [(len(words & terms(entry.keywords)), entry) for entry in SOURCES]
    return [entry for score, entry in sorted(scored, key=lambda pair: -pair[0]) if score][:limit]
