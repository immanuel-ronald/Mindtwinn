import re


class SentimentAnalyzer:

    POSITIVE_WORDS = {
        "happy", "joy", "excited", "grateful", "accomplished", "proud", "calm",
        "peaceful", "energetic", "love", "inspired", "confident", "good", "great",
        "awesome", "content", "relaxed", "optimistic", "productive", "success",
        "hopeful", "refreshed", "energized", "thriving", "relieved", "motivated",
        "joyful", "delighted", "cheerful", "satisfied", "focused", "healthy",
        "vital", "balanced", "uplifted", "serene", "enthusiastic", "supported",
        "thankful", "steady", "rested", "clear", "capable",
    }

    NEGATIVE_WORDS = {
        "sad", "anxious", "stressed", "tired", "exhausted", "angry", "frustrated",
        "lonely", "hopeless", "overwhelmed", "depressed", "fear", "worried",
        "bad", "terrible", "failure", "burnout", "disappointed", "hurt", "grief",
        "pressured", "drained", "helpless", "restless", "irritable", "miserable",
        "uneasy", "gloomy", "fatigued", "panicked", "agitated", "discouraged",
        "isolated", "struggling", "numb", "tense", "nervous", "down", "upset",
        "exhausting", "heavy", "stuck", "unmotivated",
    }

    NEGATION_WORDS = {
        "not", "never", "no", "hardly", "barely", "scarcely", "cannot", "cant",
        "dont", "didnt", "wont", "isnt", "wasnt", "wouldnt", "couldnt", "neither",
        "nor", "without",
    }

    INTENSIFIERS = {
        "very": 1.5,
        "really": 1.4,
        "extremely": 1.8,
        "deeply": 1.6,
        "incredibly": 1.7,
        "super": 1.4,
        "completely": 1.5,
        "absolutely": 1.6,
    }

    EMOTION_KEYWORDS = {
        "joy": ["happy", "joy", "joyful", "excited", "laugh", "cheerful", "smile", "delight", "delighted", "pleased", "celebrate"],
        "anxiety": ["anxious", "worry", "worried", "panic", "panicked", "nervous", "fear", "dread", "tense", "uneasy", "restless"],
        "gratitude": ["grateful", "thankful", "blessed", "appreciate", "indebted"],
        "burnout": ["exhausted", "exhausting", "burnt out", "burnout", "overwhelmed", "drained", "cannot cope", "fatigued", "depleted"],
        "calm": ["calm", "peaceful", "relaxed", "serene", "quiet", "centered", "tranquil", "balanced", "rested"],
        "productivity": ["productive", "focus", "focused", "accomplished", "completed", "progress", "achieved", "efficient"],
        "sadness": ["sad", "depressed", "down", "lonely", "miserable", "crying", "unhappy", "grief", "gloomy"],
    }

    @classmethod
    def analyze_text(cls, text: str) -> dict:
        """Analyze journal text for heuristic sentiment and emotion language signals.

        Returns non-diagnostic tone indicators with signal confidence based on text length
        and matched lexicon coverage.
        """
        if not text or not text.strip():
            return {
                "compound_score": 0.0,
                "sentiment_label": "neutral",
                "emotions": [],
                "word_count": 0,
                "signal_confidence": "none",
                "disclaimer": "Heuristic language tone signal only; not an emotional or medical diagnosis.",
            }

        cleaned_text = re.sub(r"[^\w\s]", " ", text.lower())
        tokens = cleaned_text.split()
        if not tokens:
            return {
                "compound_score": 0.0,
                "sentiment_label": "neutral",
                "emotions": [],
                "word_count": 0,
                "signal_confidence": "none",
                "disclaimer": "Heuristic language tone signal only; not an emotional or medical diagnosis.",
            }

        pos_score = 0.0
        neg_score = 0.0
        matched_tokens = 0

        for i, token in enumerate(tokens):
            multiplier = 1.0
            is_negated = False
            for j in range(max(0, i - 2), i):
                prev_word = tokens[j]
                if prev_word in cls.NEGATION_WORDS:
                    is_negated = True
                elif prev_word in cls.INTENSIFIERS:
                    multiplier *= cls.INTENSIFIERS[prev_word]

            if token in cls.POSITIVE_WORDS:
                matched_tokens += 1
                if is_negated:
                    neg_score += 1.0 * multiplier
                else:
                    pos_score += 1.0 * multiplier
            elif token in cls.NEGATIVE_WORDS:
                matched_tokens += 1
                if is_negated:
                    pos_score += 0.5 * multiplier
                else:
                    neg_score += 1.0 * multiplier

        total = pos_score + neg_score
        if total == 0:
            compound_score = 0.0
        else:
            compound_score = round(max(-1.0, min(1.0, (pos_score - neg_score) / total)), 2)

        if compound_score > 0.15:
            label = "positive"
        elif compound_score < -0.15:
            label = "negative"
        else:
            label = "neutral"

        detected_emotions = []
        for emotion, keywords in cls.EMOTION_KEYWORDS.items():
            if any(re.search(rf"\b{re.escape(keyword)}\b", cleaned_text) for keyword in keywords):
                detected_emotions.append(emotion)

        word_count = len(tokens)
        if word_count < 4 or matched_tokens == 0:
            signal_confidence = "low"
        elif word_count >= 15 and matched_tokens >= 2:
            signal_confidence = "moderate"
        else:
            signal_confidence = "fair"

        return {
            "compound_score": compound_score,
            "sentiment_label": label,
            "emotions": detected_emotions,
            "word_count": word_count,
            "signal_confidence": signal_confidence,
            "disclaimer": "Heuristic language tone signal only; not an emotional or medical diagnosis.",
        }
