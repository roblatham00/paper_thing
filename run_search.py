#!/usr/bin/env python3
from __future__ import annotations

import argparse
import shlex
import sqlite3
from pathlib import Path
from typing import Iterable

import numpy as np

from paper_corpus.pipeline.embed_abstracts import load_specter2, embed_batch
from paper_corpus.store.corpus import normalize_author_name
from paper_corpus.store.faiss_index import FaissIndex


DEFAULT_MODEL = "allenai/specter2_base"
DEFAULT_INDEX = "faiss/abstracts_specter2.faiss"
DEFAULT_SNIPPET_LEN = 240
DEFAULT_K = 10
DEFAULT_KEYWORD_LIMIT = 50


def parse_query(query: str) -> tuple[dict[str, list[str]], list[str]]:
    tokens = shlex.split(query)
    filters: dict[str, list[str]] = {"year": [], "author": [], "title": []}
    terms: list[str] = []

    for token in tokens:
        if ":" in token:
            key, value = token.split(":", 1)
            key = key.lower()
            if key in filters and value:
                filters[key].append(value)
                continue
        terms.append(token)

    return filters, terms


def embed_query(text: str, model_name: str, device: str) -> np.ndarray:
    tokenizer, model = load_specter2(model_name, device)
    vectors = embed_batch([text], tokenizer, model, 512, device)
    return vectors[0]


def fetch_metadata(conn: sqlite3.Connection, abstract_ids: Iterable[int]) -> dict[int, sqlite3.Row]:
    abstract_ids = list(abstract_ids)
    if not abstract_ids:
        return {}

    placeholders = ",".join("?" for _ in abstract_ids)
    query = f"""
        SELECT
            pa.abstract_id,
            pa.paper_id,
            p.title,
            p.year,
            substr(pa.abstract_text, 1, ?) AS snippet
        FROM paper_abstracts pa
        JOIN papers p
          ON p.paper_id = pa.paper_id
        WHERE pa.abstract_id IN ({placeholders})
    """
    rows = conn.execute(query, (DEFAULT_SNIPPET_LEN, *abstract_ids)).fetchall()
    return {row["abstract_id"]: row for row in rows}


def build_keyword_query(
    filters: dict[str, list[str]],
    terms: list[str],
    include_abstract: bool,
) -> tuple[str, list[object]]:
    joins = [
        "JOIN papers p ON p.paper_id = pa.paper_id",
    ]
    conditions: list[str] = ["pa.is_selected = 1"]
    params: list[object] = []

    if filters["author"]:
        joins.append("JOIN paper_authors pauth ON pauth.paper_id = p.paper_id")
        joins.append("JOIN authors a ON a.author_id = pauth.author_id")
        for author in filters["author"]:
            normalized = normalize_author_name(author)
            conditions.append("a.normalized_name LIKE ?")
            params.append(f"%{normalized}%")

    if filters["year"]:
        years: list[int] = []
        for value in filters["year"]:
            try:
                years.append(int(value))
            except ValueError:
                continue
        if years:
            placeholders = ",".join("?" for _ in years)
            conditions.append(f"p.year IN ({placeholders})")
            params.extend(years)

    for title in filters["title"]:
        conditions.append("p.title LIKE ?")
        params.append(f"%{title}%")

    for term in terms:
        if include_abstract:
            conditions.append("(p.title LIKE ? OR pa.abstract_text LIKE ?)")
            params.extend([f"%{term}%", f"%{term}%"])
        else:
            conditions.append("p.title LIKE ?")
            params.append(f"%{term}%")

    where_clause = " AND ".join(conditions) if conditions else "1=1"
    query = """
        SELECT DISTINCT
            pa.abstract_id
        FROM paper_abstracts pa
        {joins}
        WHERE {where_clause}
    """.format(
        joins="\n        ".join(joins),
        where_clause=where_clause,
    )

    return query, params


def keyword_search(
    conn: sqlite3.Connection,
    filters: dict[str, list[str]],
    terms: list[str],
    include_abstract: bool,
    limit: int,
) -> list[int]:
    query, params = build_keyword_query(filters, terms, include_abstract)
    query = f"{query} LIMIT {limit}"
    rows = conn.execute(query, params).fetchall()
    return [row["abstract_id"] for row in rows]


def semantic_search(
    index: FaissIndex,
    query_text: str,
    model: str,
    device: str,
    k: int,
) -> list[tuple[int, float]]:
    embedding = embed_query(query_text, model, device)
    return index.search(embedding, k=k)


def render_results(
    results: list[tuple[int, float | None]],
    metadata: dict[int, sqlite3.Row],
) -> None:
    for rank, (abstract_id, score) in enumerate(results, start=1):
        row = metadata.get(abstract_id)
        if not row:
            continue
        score_text = f"{score:.4f}" if score is not None else "-"
        print(f"{rank:2d}. score={score_text} abstract_id={abstract_id}")
        print(f"    title: {row['title']}")
        print(f"    year: {row['year']}")
        print(f"    paper_id: {row['paper_id']}")
        print(f"    snippet: {row['snippet']}")
        print()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Search abstracts with semantic and keyword filters"
    )
    parser.add_argument("query", help="Search query (supports year:, author:, title:)")
    parser.add_argument("--k", type=int, default=DEFAULT_K)
    parser.add_argument("--keyword-limit", type=int, default=DEFAULT_KEYWORD_LIMIT)
    parser.add_argument("--corpus-db", default="corpus.db")
    parser.add_argument("--index-path", default=DEFAULT_INDEX)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--device", default="cpu")
    parser.add_argument(
        "--exclude-abstract",
        action="store_true",
        help="Skip keyword matching against abstract text",
    )
    args = parser.parse_args()

    filters, terms = parse_query(args.query)
    query_text = " ".join(terms).strip()

    conn = sqlite3.connect(args.corpus_db)
    conn.row_factory = sqlite3.Row

    semantic_results: list[tuple[int, float]] = []
    if query_text:
        index = FaissIndex(dim=768, index_path=Path(args.index_path))
        index.load()
        semantic_results = semantic_search(
            index,
            query_text=query_text,
            model=args.model,
            device=args.device,
            k=args.k,
        )

    keyword_results = keyword_search(
        conn,
        filters=filters,
        terms=terms,
        include_abstract=not args.exclude_abstract,
        limit=args.keyword_limit,
    )

    combined: list[tuple[int, float | None]] = []
    seen: set[int] = set()

    for abstract_id, score in semantic_results:
        if abstract_id in seen:
            continue
        combined.append((abstract_id, score))
        seen.add(abstract_id)

    for abstract_id in keyword_results:
        if abstract_id in seen:
            continue
        combined.append((abstract_id, None))
        seen.add(abstract_id)

    metadata = fetch_metadata(conn, [aid for aid, _ in combined])
    conn.close()

    if not combined:
        print("No results.")
        return

    render_results(combined, metadata)


if __name__ == "__main__":
    main()
