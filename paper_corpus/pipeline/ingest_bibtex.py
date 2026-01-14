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

        paper_inserted = store.upsert_paper(paper)

        # Store OA abstract in separate table
        oa_is_short = False
        if paper.abstract and (
            paper_inserted
            or not store.has_abstract_from_source(paper.paper_id, "openalex")
        ):
            abstract_text = paper.abstract.strip()
            oa_is_short = len(abstract_text) < 150
            select = not oa_is_short and not store.has_selected_abstract(paper.paper_id)

            store.insert_abstract(
                paper_id=paper.paper_id,
                source="openalex",
                abstract_text=abstract_text,
                confidence=0.8,
                select=select,
            )

            if oa_is_short:
                print(
                    "    [OA] Abstract under 150 chars; trying S2 fallback"
                )

        # --- S2 abstract fallback ---
        has_abstract = store.has_selected_abstract(paper.paper_id)
        if s2_client and (not has_abstract or oa_is_short):
            s2_data = None

            if paper.doi:
                s2_data = s2_client.get_paper_by_doi(paper.doi)

            if not s2_data and paper.title:
                s2_data = s2_client.search_by_title(
                    paper.title,
                    year=paper.year,
                )

            if s2_data:
                abstract = s2_data.get("abstract")
                if abstract:
                    store.insert_abstract(
                        paper_id=paper.paper_id,
                        abstract_text=abstract,
                        source="semantic_scholar",
                        confidence=0.6,
                        select=True,
                    )
                    print(
                        f"    [S2] Abstract filled for {paper.paper_id}"
                        f" (api_key={'yes' if s2_client.api_key else 'no'})"
                    )
                    has_abstract = True

        # --- BibTeX abstract fallback ---
        bibtex_abstract = getattr(entry, "abstract", None)

        if bibtex_abstract and not has_abstract:
            print("    Inserting bibtex abstract")
            bibtex_abstract = bibtex_abstract.strip()

            store.insert_abstract(
                paper_id=paper.paper_id,
                source="bibtex",
                abstract_text=bibtex_abstract,
                confidence=0.4,
                select=True,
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

        for cited_id in resolution.get("references") or []:
            store.insert_reference(
                citing_paper_id=paper.paper_id,
                cited_paper_id=cited_id,
                source="openalex",
            )
