import os

from paper_corpus.ingest.semantic_scholar import SemanticScholarClient
from paper_corpus.ingest.openalex import OpenAlexClient
from paper_corpus.pipeline.ingest_bibtex import ingest_bibtex
from paper_corpus.store.corpus import SQLiteStore

if __name__ == "__main__":
    api_key = os.environ.get("SEMANTICSCHOLAR_API_KEY")
    if not api_key:
        # s2_client = None
        s2_client = SemanticScholarClient(api_key)
    else:
        s2_client = SemanticScholarClient(api_key)

    oa_client = OpenAlexClient(email="rross@anl.gov")
    store = SQLiteStore("corpus.db")

    ingest_bibtex("refs.bib", s2_client, oa_client, store)

    print("Ingestion complete.")

