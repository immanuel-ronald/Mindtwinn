from app.services.companion_evidence import render_evidence
from app.services.knowledge_index import retrieve_evidence


SOURCE = {
    "key": "sleep", "title": "Sleep guidance", "url": "https://www.nhs.uk/sleep",
    "attribution": "", "text": "Try a consistent wake-up time.",
}
WINDOW = {"current": {
    "start": "2026-01-01", "end": "2026-01-07",
    "findings": {
        "mood_average": {"value": 8, "observations": 3},
        "sleep_hours": {"value": 6, "observations": 4},
    },
}}
MEMORY = {"1": {"record": "memory note", "excerpt": "I like sketching lighthouses."}}


def test_abstains_with_explicit_status(db_session):
    assert retrieve_evidence(db_session, "What is the IPv6 header checksum?").status == "insufficient_evidence"
    assert retrieve_evidence(db_session, "How can I maintain a regular bedtime and sleep routine?").status == "supported"


def test_citation_with_wrong_claim_replaced_by_exact_passage():
    reply, rejected = render_evidence(
        "A fixed wake time cures insomnia. [source:sleep]", [SOURCE], {}, {},
    )
    assert rejected == 1
    assert "cures insomnia" not in reply
    assert "Try a consistent wake-up time. [1]" in reply
    assert SOURCE["url"] in reply


def test_strict_ids_and_scoped_facts():
    draft = ("Your average sleep was 8 hours.\n"
             "You mentioned that you collect cars.\n"
             "[source:invented]\n[memory:99]\n[metric:previous.sleep_hours]\n"
             "[memory:1]\n[metric:current.sleep_hours]\n[source:sleep]")
    reply, rejected = render_evidence(draft, [SOURCE], MEMORY, WINDOW)
    assert rejected == 5
    assert all(fragment not in reply for fragment in ("8 hours", "cars", "invented", "99"))
    assert "sketching lighthouses" in reply
    assert "Recorded sleep hours (2026-01-01 to 2026-01-07): 6 from 4 observed days." in reply
    assert "Try a consistent wake-up time. [1]" in reply


def test_insufficient_evidence_and_referral_are_preserved():
    reply, rejected = render_evidence(
        "Talk to a qualified health professional if these concerns persist.\n"
        "This approach cures anxiety.\nThe checksum is calculated from the header alone.",
        [], {}, {}, wants_evidence=True,
    )
    assert rejected == 1
    assert "Talk to a qualified health professional" in reply
    assert "enough relevant guidance" in reply and "cures" not in reply
    assert "checksum" not in reply
