"""Persistent, local hybrid retrieval over a curated wellness catalog."""
import hashlib
import json
import os
import re
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass
from urllib.parse import urlsplit

from sklearn.feature_extraction.text import HashingVectorizer
from sqlalchemy.exc import IntegrityError

from ai.wellness_catalog import ADDITIONAL_SOURCES
from ai.wellness_knowledge import SOURCES, terms
from app.services.wellness_embeddings import dense_similarity, local_encoder
from app.models.intelligence import WellnessKnowledgeIndex

VECTOR = HashingVectorizer(analyzer="char_wb", ngram_range=(3, 5), n_features=4096, alternate_sign=False)
CONFIG = {
    "chunk_tokens": int(os.getenv("WELLNESS_CHUNK_TOKENS", "400")),
    "overlap": int(os.getenv("WELLNESS_CHUNK_OVERLAP", "48")),
}
ORGANISATIONS = {"who.int": "WHO", "nhs.uk": "NHS", "nimh.nih.gov": "NIMH",
                 "cdc.gov": "CDC", "medlineplus.gov": "MedlinePlus", "doi.org": "Scientific literature",
                 "oxfordhealth.nhs.uk": "Oxford Health NHS", "cci.health.wa.gov.au": "Centre for Clinical Interventions",
                 "uhd.nhs.uk": "University Hospitals Dorset NHS"}
GENERIC = terms("how what where when which can could would should need want help tell find get use some any more less better time think things right amount exactly person day make")
EXPANSIONS = {
    "shut-eye": "sleep", "drift off": "fall asleep", "putting off": "procrastination",
    "get through": "cope", "worn out": "exhausted", "on edge": "stress",
}


@dataclass(frozen=True)
class RetrievalPolicy:
    dense_gate: float
    character_gate: float
    keyword_gate: float
    rerank: bool = False


CALIBRATED = RetrievalPolicy(.28, .16, .50)
CALIBRATED_CHARACTER = RetrievalPolicy(.28, .16, .50, rerank=True)


@dataclass(frozen=True)
class RetrievedEvidence:
    passages: list

    @property
    def status(self):
        return "supported" if self.passages else "insufficient_evidence"


def retrieve_evidence(db, query):
    return RetrievedEvidence(search_knowledge(db, query))


def clean(text):
    return " ".join(unicodedata.normalize("NFKC", text).split())


def chunk_text(text, chunk_tokens=400, overlap=48):
    if not 0 <= overlap < chunk_tokens <= 2000:
        raise ValueError("Require 0 <= overlap < chunk_tokens <= 2000")
    text = clean(text)
    tokens = list(re.finditer(r"\w+|[^\w\s]", text))
    for start in range(0, len(tokens), chunk_tokens - overlap):
        end = min(start + chunk_tokens, len(tokens))
        yield text[tokens[start].start():tokens[end-1].end()]
        if end == len(tokens):
            break


def embed(text):
    vector = VECTOR.transform([clean(text)]).getrow(0)
    return dict(zip(map(str, vector.indices), map(float, vector.data)))


def similarity(left, right):
    return sum(weight * right.get(key, 0.0) for key, weight in left.items())


def documents(sources=SOURCES + ADDITIONAL_SOURCES):
    for source in sources:
        hostname = urlsplit(source.url).hostname.removeprefix("www.")
        yield {**asdict(source), "document_id": source.key, "topic": source.topic, "content": source.suggestion,
               "source_organisation": ORGANISATIONS[hostname], "retrieval_date": "2026-12-14", "version": 1}


def indexed_passages(db, rebuild=False, *, encoder=None, catalog=None):
    catalog = list(documents()) if catalog is None else catalog
    model_version = encoder.version if encoder else "char-v1"
    version = hashlib.sha256(json.dumps([3, model_version, CONFIG, catalog], sort_keys=True).encode()).hexdigest()
    existing = db.get(WellnessKnowledgeIndex, version)
    if existing is not None and not rebuild:
        return existing.passages

    passages = []
    seen = set()
    for source in catalog:
        for number, passage in enumerate(chunk_text(source["content"], **CONFIG)):
            identity = (source["url"], passage.casefold())
            if identity in seen:
                continue
            seen.add(identity)
            passages.append({**source, "chunk": number, "text": passage,
                             "embedding": embed(source["keywords"] + " " + passage)})
    if encoder:
        vectors = encoder.encode([item["title"] + ". " + item["text"] for item in passages])
        for item, vector in zip(passages, vectors, strict=True):
            item["dense_embedding"] = vector
            item["embedding_model"] = model_version
    if existing is not None:
        existing.passages = passages
    else:
        try:
            with db.begin_nested():
                db.add(WellnessKnowledgeIndex(version=version, passages=passages))
                db.flush()
        except IntegrityError:
            existing = db.get(WellnessKnowledgeIndex, version)
            if existing is None:
                raise
            return existing.passages
    db.commit()
    return passages


def _public_passage(item):
    return {key: value for key, value in item.items() if key not in {"embedding", "dense_embedding"}}


def search_knowledge(db, query, limit=None, *, topic=None, organisation=None, threshold=None,
                     mode="auto", catalog=None, policy=None, expand=False, profile=False):
    limit = limit if limit is not None else max(1, min(5, int(os.getenv("WELLNESS_TOP_K", "3"))))
    threshold = threshold if threshold is not None else float(os.getenv("WELLNESS_SIMILARITY_THRESHOLD", "0.16"))
    dense_threshold = float(os.getenv("WELLNESS_DENSE_THRESHOLD", "0.32"))
    encoder = None if mode in {"character", "calibrated-character"} else local_encoder()
    if encoder is None and mode in {"semantic", "hybrid", "calibrated"}:
        raise RuntimeError("The local semantic model is unavailable.")
    try:
        dense_query = encoder.encode([query])[0] if encoder else None
        passages = indexed_passages(db, encoder=encoder, catalog=catalog)
    except Exception:
        if mode != "auto" or not encoder:
            raise
        return search_knowledge(db, query, limit, topic=topic, organisation=organisation,
                                threshold=threshold, mode="calibrated-character", catalog=catalog,
                                policy=policy, expand=expand, profile=profile)
    if expand:
        original = query.casefold()
        additions = [target for phrase, target in EXPANSIONS.items()
                     if re.search(rf"\b{re.escape(phrase)}\b", original)]
        query = " ".join([query, *additions])
    vector, words = embed(query), terms(query)
    vocabulary = [terms(item["keywords"]) for item in passages]
    frequencies = Counter(word for keywords in vocabulary for word in keywords)
    candidates = []
    for index, item in enumerate(passages):
        if topic and item["topic"].casefold() != topic.casefold():
            continue
        if organisation and item["source_organisation"].casefold() != organisation.casefold():
            continue
        matches = words & vocabulary[index]
        lexical = len(matches)
        relevance = similarity(vector, item["embedding"])
        specificity = sum(1 / frequencies[word] ** .5 for word in sorted(matches - GENERIC))
        dense = dense_similarity(dense_query, item["dense_embedding"]) if dense_query is not None else None
        candidates.append((item, lexical, relevance, specificity, dense))
    if profile:
        return candidates
    if policy is None and mode in {"auto", "calibrated", "calibrated-character"}:
        policy = CALIBRATED if encoder else CALIBRATED_CHARACTER
    return rank_knowledge(candidates, limit, mode, threshold, dense_threshold, policy)


def rank_knowledge(candidates, limit, mode="calibrated", threshold=.16, dense_threshold=.32, policy=None):
    lexical_ranks, dense_ranks = [], []
    if policy:
        candidates = [
            row for row in candidates
            if (row[4] is not None and row[4] >= policy.dense_gate)
            or (row[2] >= policy.character_gate and row[3] >= policy.keyword_gate)
        ]
    for index, (_, lexical, relevance, specificity, dense) in enumerate(candidates):
        if lexical or relevance >= threshold:
            weight = specificity if policy and policy.rerank else lexical
            lexical_ranks.append((index, weight * 0.25 + relevance))
        if dense is not None and dense >= min(dense_threshold, policy.dense_gate if policy else dense_threshold):
            dense_ranks.append((index, dense))

    def ranked(rows):
        return [index for index, _ in sorted(rows, key=lambda entry: -entry[1])]

    lexical, semantic = ranked(lexical_ranks), ranked(dense_ranks)
    if mode == "semantic":
        ordering = semantic
    elif dense_ranks:
        # Rank fusion avoids comparing lexical overlap and cosine on incompatible scales.
        scores = {}
        for collection in (lexical, semantic):
            for rank, index in enumerate(collection, 1):
                scores[index] = scores.get(index, 0) + 1 / (20 + rank)
        ordering = sorted(scores, key=scores.get, reverse=True)
    else:
        ordering = lexical
    picked = {}
    for index in ordering:
        item = candidates[index][0]
        picked.setdefault(item["key"], _public_passage(item))
        if len(picked) >= limit:
            break
    return list(picked.values())
