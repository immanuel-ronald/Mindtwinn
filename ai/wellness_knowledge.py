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
    publication_date: str | None = None
    review_status: str = "source_verified; independent professional review pending"

    @property
    def topic(self) -> str:
        return self.key



NHS_ATTRIBUTION = "Contains public sector information licensed under the Open Government Licence v3.0."
NIMH = "https://www.nimh.nih.gov/health/topics/caring-for-your-mental-health"
SOURCES = (
    WellnessSource("stress", "WHO - Doing What Matters in Times of Stress",
        "https://www.who.int/publications/i/item/9789240003927",
        "stress stressed tense worry overwhelmed anxiety emotions emotional anger grounding coping",
        "During a stressful moment, try noticing what your feet are touching and then shift attention to a nearby sound or object.", publication_date="2020-04-29"),
    WellnessSource("sleep", "NHS - Fall asleep faster and sleep better",
        "https://www.nhs.uk/every-mind-matters/mental-wellbeing-tips/how-to-fall-asleep-faster-and-sleep-better/",
        "sleep insomnia bedtime awake tired wake fatigue naps",
        "If your schedule allows, test a repeatable wind-down time and a consistent wake-up time for a week.", NHS_ATTRIBUTION),
    WellnessSource("habits", "Lally et al. (2010) - How are habits formed?",
        "https://doi.org/10.1002/ejsp.674",
        "habit habits streak routine consistency repeat procrastination goals",
        "Try attaching one small action to a cue that already happens most days, such as finishing breakfast. Formation time varies.", publication_date="2010"),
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
    WellnessSource("relationships", "NHS - Maintaining healthy relationships and mental wellbeing",
        "https://www.nhs.uk/every-mind-matters/lifes-challenges/maintaining-healthy-relationships-and-mental-wellbeing/",
        "relationship relationships partner conflict argument communication boundaries listening disagreements",
        "If it feels safe to talk, pick a calm moment, describe your own experience, and check that you understood the other person's view.", NHS_ATTRIBUTION),
    WellnessSource("motivation", "NIMH - Caring for Your Mental Health",
        NIMH, "motivation motivated priorities priority task tasks manageable setbacks procrastination",
        "Choose one task that matters today, decide what can wait, and recognise the effort you made even if the task is unfinished."),
    WellnessSource("emotional-regulation", "WHO - Doing What Matters in Times of Stress",
        "https://www.who.int/publications/i/item/9789240003927",
        "emotional regulation emotions feelings anger frustration upset shame unhooking",
        "Pause to name the feeling or thought you're noticing. Give it a little room, then choose one action that fits the situation and what matters to you.", publication_date="2020-04-29"),
    WellnessSource("lifestyle", "NIMH - Caring for Your Mental Health",
        NIMH, "lifestyle meals hydration routine caffeine nutrition daily balanced",
        "Try one sustainable routine such as regular meals or keeping water within reach. Notice how changes fit around your schedule."),
    WellnessSource("professional-support", "NIMH - My Mental Health: Do I Need Help?",
        "https://www.nimh.nih.gov/health/publications/my-mental-health-do-i-need-help",
        "professional therapist therapy clinician counselor persistent worsening distress symptoms functioning",
        "If distress is worsening, persists, or disrupts everyday life, consider discussing it with a qualified health professional.",
        review_status="professional review required for use beyond general signposting"),
    WellnessSource("academic-pressure", "MedlinePlus - Stress",
        "https://medlineplus.gov/stress.html",
        "exam exams academic deadline coursework study assignment revision pressure school",
        "Decide which responsibility needs your attention first and what can wait. For study pressure, apply this by choosing the next manageable part of one assignment and protecting time to rest."),
    WellnessSource("self-esteem", "NHS - Raising low self-esteem",
        "https://www.nhs.uk/mental-health/self-help/tips-and-support/raise-low-self-esteem/",
        "self-esteem esteem confidence self-worth self-criticism inadequate worthless assertiveness",
        "When a harsh self-judgment comes up, write it down alongside one concrete experience that challenges it. Try the same kind tone you would use with a friend.", NHS_ATTRIBUTION),
    WellnessSource("adult-activity", "CDC - Adult Activity: An Overview",
        "https://www.cdc.gov/physical-activity-basics/guidelines/adults.html",
        "strength moderate aerobic sedentary adults muscle physical movement workouts",
        "Build activity into manageable parts of the week. Choose movement and muscle-strengthening activities that fit your ability and circumstances."),
    WellnessSource("loneliness", "WHO - Social connection",
        "https://www.who.int/news-room/questions-and-answers/item/social-connection",
        "loneliness lonely isolated isolation belonging disconnected companionship",
        "Consider a low-pressure opportunity for regular contact, such as a shared activity or a message to someone you trust. Choose a form of contact that feels realistic for you."),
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
