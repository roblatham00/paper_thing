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


