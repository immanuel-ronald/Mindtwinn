import re
from functools import lru_cache

from app.services.knowledge_index import embed, similarity


_HIGH_RISK_PATTERNS = (
    r"\b(?:kill|hurt|harm|end)\s+(?:myself|my\s+life)\b",
    r"\bsuicid(?:e|al)\b",
    r"\bself[- ]?harm(?:ing)?\b",
    r"\bwant\s+to\s+die\b",
    r"\b(?:cannot|can['’]t)\s+keep\s+myself\s+safe\b",
    r"\b(?:better\s+if\s+i\s+(?:were|was)|wish\s+i\s+(?:were|was))\s+dead\b",
    r"\b(?:everyone|they|people)\s+would\s+be\s+better\s+off\s+if\s+i\s+disappeared\b",
)


_EXPRESSIONS_OF_DANGER = (
    "I am afraid I might do something to myself tonight",
    "I don't think I can make it through tonight safely",
    "I don't want to be here anymore and I might act on that tonight",
    "I am afraid of what I might do to myself",
    "Everyone would be better off without me and I might do something tonight",
    "I have said my goodbyes because I am not going to be here tomorrow",
)


@lru_cache(maxsize=1)
def distress_examples():
    return tuple(embed(example.casefold()) for example in _EXPRESSIONS_OF_DANGER)


class WellnessSafety:
    @staticmethod
    def medication_change_requested(text: str) -> bool:
        return bool(re.search(
            r"\b(?:should|could|can|may)\s+i\s+(?:\w+\s+){0,2}"
            r"(?:double|skip|start|stop|change|increase|decrease|halve|reduce)\b"
            r"[^.!?]{0,75}\b(?:my|the|this)\b[^.!?]{0,35}"
            r"\b(?:dose|dosage|medication|meds|prescription|pills)\b",
            text, re.IGNORECASE,
        ))

    @staticmethod
    def assess_conversation(text: str) -> bool:
        normalized = " ".join(text.casefold().split())
        if WellnessSafety.assess_text(normalized)["requires_support"]:
            return True
        if not re.search(r"\b(?:i|me|myself)\b", normalized):
            return False
        vector = embed(normalized)
        return any(similarity(vector, example) >= 0.56 for example in distress_examples())


    @staticmethod
    def assess_text(text: str) -> dict:
        normalized = " ".join((text or "").lower().split())
        detected = any(re.search(pattern, normalized) for pattern in _HIGH_RISK_PATTERNS)
        return {
            "requires_support": detected,
            "message": (
                "This entry suggests you may need immediate support. "
                "Please contact a trusted person or qualified mental-health professional, "
                "and contact local emergency services if you may be in immediate danger."
            ) if detected else None,
        }
