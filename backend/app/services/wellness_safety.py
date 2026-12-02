import re


_HIGH_RISK_PATTERNS = (
    r"\b(?:kill|hurt|harm|end)\s+(?:myself|my\s+life)\b",
    r"\bsuicid(?:e|al)\b",
    r"\bself[- ]?harm(?:ing)?\b",
    r"\bwant\s+to\s+die\b",
)


class WellnessSafety:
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
