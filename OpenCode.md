# OpenCode.md

## Build, Lint, and Test

- **Setup:**  
  `conda env create -f environment.yml && conda activate paper-corpus`
- **Run main steps:**  
  ```
  python run_ingest.py
  python run_identity.py
  python run_embed.py
  ```
- **Check pipeline/output:**  
  Use `*_check.sh` scripts (`abstracts_check.sh`, `corpus_check.sh`, `identity_check.sh`, `embeddings_check.sh`) for DB inspection.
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
