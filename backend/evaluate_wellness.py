"""Compare retrieval modes on frozen labels using an isolated SQLite database."""
import argparse
import os
from itertools import product
from pathlib import Path
import sys
from statistics import median, quantiles
from time import perf_counter
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from ai.wellness_knowledge import SOURCES
from app.database.base import Base
from app.database.database import SessionLocal, engine
from app.services.knowledge_index import RetrievalPolicy, documents, rank_knowledge, search_knowledge
from wellness_eval_cases import evaluation_cases


def evaluate(db, split, mode, catalog, show_failures):
    cases = [row for row in evaluation_cases() if row[0] == split]
    metrics = dict.fromkeys((1, 3, 5), 0)
    durations, reciprocal = [], []
    answered = negatives = abstained = valid = cited = false_rejected = 0
    search_knowledge(db, "warmup", mode=mode, catalog=catalog)
    for _, query, labels in cases:
        started = perf_counter()
        passages = search_knowledge(db, query, 5, mode=mode, catalog=catalog)
        durations.append((perf_counter() - started) * 1000)
        hits = [item["document_id"] in labels for item in passages]
        cited += len(passages)
        valid += sum(urlparse(item["url"]).scheme == "https" and
                     any(doc["document_id"] == item["document_id"] and doc["url"] == item["url"] for doc in catalog)
                     for item in passages)
        if labels:
            # Labels identify interchangeable passages. Score whether any relevant passage was found.
            answered += 1
            false_rejected += not passages
            for k in metrics:
                metrics[k] += any(hits[:k])
            reciprocal.append(next((1 / i for i, hit in enumerate(hits, 1) if hit), 0))
            if show_failures and not any(hits):
                print("MISS", query, "|", ", ".join(p["document_id"] for p in passages))
        else:
            negatives += 1
            abstained += not passages
    recalls = " ".join(f"Recall@{k}={count / answered:.1%}" for k, count in metrics.items())
    print(f"{split}, {mode}, {len(catalog)} docs, {len(cases)} prompts: {recalls} "
          f"MRR@5={sum(reciprocal) / answered:.3f} OOD rejection={abstained}/{negatives} "
          f"in-domain false rejection={false_rejected}/{answered} "
          f"valid source mapping={valid}/{cited} median/p95={median(durations):.1f}/"
          f"{quantiles(durations, n=100)[94]:.1f} ms")


def calibrate(db, catalog):
    cases = [(query, labels) for split, query, labels in evaluation_cases() if split == "development"]
    for mode, expand in (("hybrid", False), ("hybrid", True), ("character", False)):
        rows, elapsed = [], []
        search_knowledge(db, "warmup", mode=mode, catalog=catalog, profile=True)
        for query, labels in cases:
            started = perf_counter()
            profile = search_knowledge(db, query, mode=mode, catalog=catalog, expand=expand, profile=True)
            elapsed.append((perf_counter() - started) * 1000)
            rows.append((profile, labels))
        best = {}
        for dense, char, keyword, rerank in product((.28, .32, .36), (.16, .20, .24), (.50, .75, 1., 1.25), (False, True)):
            policy = RetrievalPolicy(dense, char, keyword, rerank)
            found = [([item["key"] for item in rank_knowledge(profile, 5, policy=policy)], labels)
                     for profile, labels in rows]
            rejected = sum(not items for items, labels in found if not labels)
            false_rejected = sum(not items for items, labels in found if labels)
            reciprocal = sum(next((1 / rank for rank, item in enumerate(items, 1) if item in labels), 0)
                             for items, labels in found if labels)
            recall = sum(bool(set(items) & labels) for items, labels in found if labels)
            score = (rejected >= 3, false_rejected <= 5, recall, reciprocal, rejected, -false_rejected)
            if rerank not in best or score > best[rerank][0]:
                best[rerank] = score, policy
        print(mode, "expansion", expand, "{acceptable OOD, acceptable false rejection, hits@5, reciprocal sum, OOD rejects, negative false rejects}",
              best, flush=True)
        for rerank, (_, policy) in best.items():
            timings = []
            for _ in range(10):
                for profile, _labels in rows:
                    started = perf_counter()
                    rank_knowledge(profile, 5, policy=policy)
                    timings.append((perf_counter() - started) * 1000)
            print(f"  rerank={rerank} profiling median={median(elapsed):.1f} ms; "
                  f"ranking median={median(timings):.3f} ms", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--show-failures", action="store_true")
    parser.add_argument("--calibrate", action="store_true", help="Evaluate candidate policies on development only.")
    args = parser.parse_args()
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if args.calibrate:
            calibrate(db, list(documents()))
            sys.exit()
        for split in ("development", "held-out"):
            for mode, catalog in (("character", list(documents(SOURCES))), *(
                (mode, list(documents())) for mode in ("character", "semantic", "hybrid", "calibrated", "calibrated-character")
            )):
                try:
                    evaluate(db, split, mode, catalog, args.show_failures and split == "held-out" and mode == "calibrated")
                except RuntimeError as error:
                    print(f"{split}, {mode}: unavailable ({error})")
