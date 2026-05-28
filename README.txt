# What is this?

It's a project to prototype a paper corpus management system. Current focus
is on ingest starting from bibtex, identification of authors, and embedding of abstracts.

# Quick start

## Create and activate an environment.

conda env create -f environment.yml
conda activate paper-corpus

### Slightly different on Aurora
moudle load frameworks
python -m venv paper-corpus --system-site-packages
source paper-corpus/bin/activate
pip install -r requirements-aurora.txt

## Optionally provide a bibtex file.

Scripts will work from refs.bib, so replace it if you like.

## Optionally provide a Semantic Scholar API key.

Define SEMANTICSCHOLAR_API_KEY if you have one that works.

## Run steps.

python run_ingest.py

python run_identity.py

python run_embed.py

## Check output.

*_check.sh will interrogate the corpus.db, identity.db, and embeddings.db and provide some info on what's in them.

# Random notes

Paper (identity & metadata)
 ├─ Structure (sections)
 │   ├─ Content units (paragraphs, equations, captions)
 │   │   ├─ Embeddings (plural, model-specific)
 │   │   └─ Provenance (where did this text come from?)
 ├─ Citations (graph edges)
 └─ Artifacts (PDF, figures, tables)

You can implement this incrementally:

Phase 1
- Paper
- Sections (title + order)
- Abstract as a content unit

Phase 2
- Paragraph-level content units
- Chunk embeddings

Phase 3
- Citation contexts
- Figures / tables
- Section-aware prompting


