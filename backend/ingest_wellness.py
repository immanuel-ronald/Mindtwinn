"""Run from the repository root after Alembic upgrade, using the backend interpreter."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database.database import SessionLocal
from app.services.knowledge_index import indexed_passages
from app.services.wellness_embeddings import local_encoder


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest the curated MindTwinn wellness catalog.")
    parser.add_argument("--rebuild", action="store_true", help="Recompute vectors for the current catalog version.")
    parser.add_argument("--character", action="store_true", help="Build the network-independent character fallback.")
    args = parser.parse_args()
    encoder = None if args.character else local_encoder()
    print("Embedding mode:", encoder.version if encoder else "character fallback")
    with SessionLocal() as db:
        passages = indexed_passages(db, rebuild=args.rebuild, encoder=encoder)
        print(f"Indexed {len(passages)} passages from {len({item['document_id'] for item in passages})} documents.")
