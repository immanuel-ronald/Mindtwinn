"""Conservative validation and rendering of Companion evidence references."""

import re
import unicodedata

REFERENCE = re.compile(r"\[(source|memory|metric):([^\]\r\n]+)\]")
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z])|\r?\n")
MEMORY_ASSERTION = re.compile(
    r"\b(?:you (?:previously |once |often )?(?:mentioned|said|told me|shared|prefer|usually|always|enjoy|like|tend to)"
    r"|you (?:used to|have been|previously|last (?:week|month|year))\b"
    r"|your (?:favou?rite|usual|preferred|preference|journal|past conversations?)|I remember)\b", re.I,
)
MEASURED_ASSERTION = re.compile(
    r"\b(?:your|you)\b[^.!?]*\b(?:averag\w*|baseline|trend|recorded|logged|improved|declined|check-ins?)\b"
    r"|\b(?:records|logs|baseline)\b[^.!?]*\b(?:show|suggest)\b", re.I,
)
HEALTH_ASSERTION = re.compile(
    r"\b(?:cures?|treats?|prevents?|guarantees?|clinically proven|scientifically proven|boosts?|"
    r"regulates?|resets?|increases?|reduces?|lowers?|causes?|significantly|percent|hours of sleep per night)\b", re.I,
)
SOURCE_ASSERTION = re.compile(r"\b(?:according to|research (?:shows|suggests)|studies (?:show|suggest)|"
                              r"the evidence (?:shows|suggests))\b", re.I)
REFERRAL = re.compile(r"\b(?:seek|contact|talk to|reach out to)\b[^.!?]*\b(?:health professional|doctor|"
                      r"emergency services|prescriber|pharmacist|trusted person)\b", re.I)
QUALIFIER = "I couldn't verify part of that reply from the available guidance or records."
PERSONAL_NUMBER = re.compile(
    r"\b(?:you|your)\b[^.!?]*(?:\d+(?:\.\d+)?|\b(?:one|two|three|four|five|six|seven|eight|nine|ten)\b)"
    r"[^.!?]*\b(?:hours?|minutes?|times?|days?|nights?|points?|percent|check-ins?)\b", re.I,
)


def plain(text):
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold()))


def measured_facts(summary):
    """Render facts from typed metrics, retaining metric, period and observation count."""
    facts = {}
    summary = summary or {}
    for period in ("current", "previous"):
        window = summary.get(period, {})
        for metric, data in window.get("findings", {}).items():
            value = data["value"]
            if not isinstance(value, (float, int)) or isinstance(value, bool):
                continue
            label = metric.replace("_", " ")
            unit = "%" if metric == "habit_adherence" else ""
            facts[f"{period}.{metric}"] = (
                f"Recorded {label} ({window['start']} to {window['end']}): "
                f"{value}{unit} from {data['observations']} observed days."
            )
        for index, association in enumerate(window.get("associations", ()), 1):
            if association.get("status") != "observed":
                continue
            facts[f"{period}.association.{index}"] = (
                f"Recorded association for {association['pair']} ({window['start']} to {window['end']}): "
                f"correlation {association['correlation']} across {association['sample_size']} paired days. "
                "This association does not establish causation."
            )
    for category, statistics in summary.get("statistics", {}).items():
        for metric, value in statistics.items():
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                label = metric.replace("_", " ")
                facts[f"report.{category}.{metric}"] = (
                    f"Recorded {category} · {label} ({summary['start']} to {summary['end']}): {value}."
                )
    return facts


def render_evidence(reply, sources, memory, summary, *, wants_evidence=False):
    allowed = {source["key"]: source for source in sources}
    metrics = measured_facts(summary)
    bare = "|".join(re.escape(key) for key in allowed)
    if bare:
        reply = re.sub(rf"\[({bare})\](?!\()", r"[source:\1]", reply)
    reply = re.sub(r"https?://[^\s)]+", "", reply.split("\n\nSources\n", 1)[0])
    cited, result, rejected = {}, [], 0
    attempted_sources, rendered = [], set()

    def source_line(key):
        source = allowed[key]
        cited.setdefault(key, len(cited) + 1)
        return f"One option from the listed guidance: {source['text']} [{cited[key]}]"

    for line in SENTENCE.split(reply):
        refs = REFERENCE.findall(line)
        body = REFERENCE.sub("", line).strip().strip("-*# .:")
        if not refs and not body:
            continue
        if refs:
            if len(refs) != 1:
                rejected += 1
                attempted_sources.extend(key for kind, key in refs if kind == "source" and key in allowed)
                continue
            kind, key = refs[0]
            if (kind, key) in rendered:
                continue
            if kind == "source" and key in allowed:
                if body and plain(body) != plain(allowed[key]["text"]):
                    rejected += 1
                    attempted_sources.append(key)
                    continue
                result.append(source_line(key))
            elif kind == "memory" and key in memory:
                rejected += bool(body)
                excerpt = re.sub(r"https?://[^\s]+", "[link omitted]", memory[key]["excerpt"])
                excerpt = " ".join(excerpt.split()).replace("[", "(").replace("]", ")")
                result.append(f"From your shared records ({memory[key]['record']}): “{excerpt}”")
            elif kind == "metric" and key in metrics:
                rejected += bool(body)
                result.append(metrics[key])
            else:
                rejected += 1
                continue
            rendered.add((kind, key))
        elif re.search(r"\[\d+\]", line) or MEMORY_ASSERTION.search(body) or MEASURED_ASSERTION.search(body) or SOURCE_ASSERTION.search(body) or (
            (HEALTH_ASSERTION.search(body) or PERSONAL_NUMBER.search(body)) and not REFERRAL.search(body)
        ):
            rejected += 1
        elif not wants_evidence or allowed or REFERRAL.search(body):
            result.append(line.strip())
    if not cited and allowed and (wants_evidence or attempted_sources):
        result.append(source_line(attempted_sources[0] if attempted_sources else next(iter(allowed))))
    if rejected:
        result.append(QUALIFIER)
    if wants_evidence and not allowed:
        result.append("I don't have enough relevant guidance in my sources to support an evidence-based recommendation here.")
    if not rejected and not rendered and not cited and not (wants_evidence and not allowed):
        return reply.strip()[:12000], 0
    footer = []
    for key, number in cited.items():
        source = allowed[key]
        attribution = f" | {source['attribution']}" if source["attribution"] else ""
        footer.append(f"[{number}] {source['title']} | {source['url']}{attribution}")
    suffix = "\n\nSources\n" + "\n".join(footer) if footer else ""
    return "\n\n".join(dict.fromkeys(result))[:12000 - len(suffix)] + suffix, rejected
