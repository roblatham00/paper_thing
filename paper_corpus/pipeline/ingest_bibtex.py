from paper_corpus.ingest.bibtex import parse_bibtex_file
from paper_corpus.ingest.resolver import resolve_entry


def ingest_bibtex(path, s2_client, oa_client, store):
    entries = parse_bibtex_file(path)

    for entry in entries:
        store.save_raw_bibtex(entry)

        paper, resolution = resolve_entry(entry, s2_client, oa_client)
        store.save_resolution(entry.bibtex_key, resolution)

        if not paper:
            continue

        store.upsert_paper(paper)

        # Store abstract as in separate table
        if paper.abstract:
            store.insert_abstract(
                paper_id=paper.paper_id,
                source="openalex",
                abstract_text=paper.abstract,
                confidence=0.8,
                select=True,
            )

        # --- BibTeX abstract fallback ---
        bibtex_abstract = getattr(entry, "abstract", None)

        if bibtex_abstract:
            print("    bibtex abstract found")
            bibtex_abstract = bibtex_abstract.strip()
            select = not store.has_selected_abstract(paper.paper_id)

            store.insert_abstract(
                paper_id=paper.paper_id,
                source="bibtex",
                abstract_text=bibtex_abstract,
                confidence=0.4,
                select=select,
            )



        # 🔹 NEW: normalize authors
        for idx, author in enumerate(paper.authors):
            author_id = author.get("author_id")
            name = author.get("name")
            orcid = author.get("orcid")

            if not author_id or not name:
                continue

            store.upsert_author(author_id, name, orcid)
            store.link_paper_author(
                paper_id=paper.paper_id,
                author_id=author_id,
                position=idx,
            )

        for cited_id in resolution["references"]:
            store.insert_reference(
                citing_paper_id = paper.paper_id, cited_paper_id=cited_id, source="openalex"
            )
