# OpenCode.md

## Build, Lint, and Test

- **Setup:**  
  `conda env create -f environment.yml && conda activate paper-corpus`
- **Run end-to-end pipeline:**  
  `python run_pipeline.py --bibtex refs.bib`  
  Add `--no-s2` to skip Semantic Scholar lookups.
- **Run individual steps:**  
  ```
  python run_ingest.py --bibtex refs.bib --corpus-db corpus.db
  python run_identity.py --corpus-db corpus.db --identity-db identity.db
  python run_embed.py --corpus-db corpus.db --embeddings-db embeddings.db
  python run_index.py --embeddings-db embeddings.db --index-path faiss/abstracts_specter2.faiss --overwrite
  ```
- **Customize artifact locations:**  
  Use `--db-dir` on `run_pipeline.py`, or pass `--corpus-db`, `--identity-db`, `--embeddings-db`, and `--index-path` per script.
- **Check pipeline/output:**  
  Use `*_check.sh` scripts (`abstracts_check.sh`, `corpus_check.sh`, `identity_check.sh`, `embeddings_check.sh`) or `python run_smoke_check.py` for basic validation.
- **Scale test report:**  
  `python run_scale_test.py --bibtex ross_proceedings.bib --db-dir scale_artifacts --overwrite-index --no-s2`
- **Search CLI:**  
  `python run_search.py "author:Ross year:2024"`  
  Add free text for semantic search, use `--exclude-abstract` to skip abstract keyword matching. Output includes title, year, score, snippet, and IDs.
- **Lint:**  
  Recommend: `ruff paper_corpus/` or `flake8 paper_corpus/`
- **Test:**  
  *No automated tests detected; scripts are designed for pipeline operation. To check a component, run the relevant script above.*

## Code Style Guidelines

- **Imports:**  
  Standard library first, then third-party, then local (`paper_corpus.`). Avoid unused imports.
- **Formatting:**  
  Follow [PEP8](https://peps.python.org/pep-0008/). Use 4 spaces, no tabs.
- **Types:**  
  Use Python 3.10+ type hints everywhere, including union types (`str | None`).  
  Data models use `@dataclass`.
- **Naming:**  
  - Modules, variables, and functions: `snake_case`
  - Classes: `CamelCase`
  - Constants: `UPPER_SNAKE_CASE`
- **Error Handling:**  
  - Use Python exceptions (avoid bare except).
  - Print/log errors for HTTP/API/database operations where failure is possible, continue processing when safe.
  - Defensive null checks for optional fields.
- **Other:**  
  - SQL: use parameterized queries, avoid injection risks.
  - Command-line: Use absolute paths in scripts.
  - Do not add license/copyright headers unless explicitly instructed.
- **Docs:**  
  Classes and complex functions require docstrings; modules need high-level comments as needed.
