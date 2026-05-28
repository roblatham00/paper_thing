#!/usr/bin/env python3

import argparse
import torch

from paper_corpus.store.corpus import SQLiteStore
from paper_corpus.store.embeddings import EmbeddingStore
from paper_corpus.pipeline.embed_abstracts import embed_abstracts

def choose_device(requested: str | None = None) -> str:
    """
    Select the best available torch device.

    Priority:
      1. Explicit user request
      2. Apple MPS (Apple Silicon)
      3. Intel XPU
      4. CUDA
      5. CPU
    """
    if requested:
        return requested

    if torch.backends.mps.is_available():
        return "mps"

    if torch.xpu.is_available():
        return "xpu"

    if torch.cuda.is_available():
        return "cuda"

    return "cpu"


def main():
    parser = argparse.ArgumentParser(
        description="Embed paper abstracts using SPECTER2"
    )
    parser.add_argument("--corpus-db", default="corpus.db")
    parser.add_argument("--embeddings-db", default="embeddings.db")
    parser.add_argument(
        "--model",
        default="allenai/specter2_base",
    )
    parser.add_argument(
        "--device",
        help="Force device: cpu, cuda, xpu, or mps (default: auto)",
    )
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--max-tokens", type=int, default=512)
    parser.add_argument(
        "--all-abstracts",
        action="store_true",
        help="Embed all abstracts, not just selected ones",
    )

    args = parser.parse_args()

    device = choose_device(args.device)
    print(f"Using device: {device}")

    corpus = SQLiteStore(args.corpus_db)
    embeddings = EmbeddingStore(args.embeddings_db)

    embed_abstracts(
        corpus,
        embeddings,
        model_name=args.model,
        device=device,
        batch_size=args.batch_size,
        max_tokens=args.max_tokens,
        selected_only=not args.all_abstracts,
    )

    embeddings.close()
    corpus.close()


if __name__ == "__main__":
    main()

