#!/usr/bin/env python3

import argparse

from paper_corpus.pipeline.build_faiss import build_faiss_index


def main():
    parser = argparse.ArgumentParser(
        description="Build FAISS index from embeddings"
    )
    parser.add_argument("--embeddings-db", default="embeddings.db")
    parser.add_argument("--model", default="allenai/specter2_base")
    parser.add_argument(
        "--index-path",
        default="faiss/abstracts_specter2.faiss",
    )
    parser.add_argument("--dim", type=int, default=768)
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite an existing FAISS index",
    )
    args = parser.parse_args()

    build_faiss_index(
        embeddings_db=args.embeddings_db,
        model_name=args.model,
        index_path=args.index_path,
        dim=args.dim,
        overwrite=args.overwrite,
    )


if __name__ == "__main__":
    main()
