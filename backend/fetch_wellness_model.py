"""Download and verify the pinned optional wellness model for local CPU inference."""
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

from app.services.wellness_embeddings import MODEL_REVISION

FILES = {
    "model.onnx": ("onnx/model_quint8_avx2.onnx", "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21"),
    "tokenizer.json": ("tokenizer.json", "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037"),
}


if __name__ == "__main__":
    folder = Path(__file__).resolve().parent / ".model-cache" / "minilm"
    folder.mkdir(parents=True, exist_ok=True)
    base = f"https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/{MODEL_REVISION}"
    for filename, (remote, expected) in FILES.items():
        destination = folder / filename
        if destination.is_file() and sha256(destination.read_bytes()).hexdigest() == expected:
            print(f"{filename} verified")
            continue
        from ssl import create_default_context

        context = create_default_context()
        with urlopen(f"{base}/{remote}", timeout=30, context=context) as response:
            content = response.read(32 * 1024 * 1024)
        if sha256(content).hexdigest() != expected:
            raise SystemExit(f"Checksum mismatch: {filename}")
        temporary = destination.with_suffix(".download")
        temporary.write_bytes(content)
        temporary.replace(destination)
        print(f"{filename} downloaded and verified")
