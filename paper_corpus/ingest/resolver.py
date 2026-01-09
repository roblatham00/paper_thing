from paper_corpus.model.paper import Paper
from paper_corpus.model.paper import Paper
from paper_corpus.ingest.openalex import reconstruct_abstract, extract_references
import re
import time

def resolve_entry(entry, s2_client, oa_client, delay=1):
    normalized_title = normalize_string(entry.title)

    print(f"Resolving {entry.bibtex_key}")
    print("  DOI:", normalize_doi(entry.doi))
    print("  Title:", entry.title)
    # print("  Normalized Title:", normalized_title)
    # print("  Year:", entry.year)
    time.sleep(delay)

    if oa_client and entry.doi:
        data = oa_client.get_work_by_doi(normalize_doi(entry.doi))
        print("  OA DOI lookup:", "HIT" if data else "MISS")
        if data:
            return paper_from_openalex(data), {
                "provider": "openalex",
                "method": "doi",
                "confidence": 0.95,
                "references": extract_references(data)
            }

    if s2_client and entry.doi:
        data = s2_client.get_paper_by_doi(normalize_doi(entry.doi))
        print("  S2 DOI lookup:", "HIT" if data else "MISS")
        if data:
            return paper_from_s2(data), {"method": "doi", "confidence": 0.99, "references": None}

    if oa_client and entry.title:
        data = oa_client.search_by_title(entry.title, entry.year)
        print("  OA Title lookup:", f"HIT" if data else "MISS")
        if data:
            return paper_from_openalex(data), {
                "provider": "openalex",
                "method": "title",
                "confidence": 0.80,
                "references": extract_references(data)
            }

    if s2_client and entry.title:
        data = s2_client.search_by_title(normalized_title, entry.year)
        print("  S2 Title lookup:", "HIT" if data else "MISS")
        if data:
            return paper_from_s2(data), {"method": "title_search", "confidence": 0.85, "references": None}

    return None, {"method": "unresolved", "confidence": 0.0, "references": None}


def paper_from_s2(data: dict) -> Paper:
    return Paper(
        paper_id=data["paperId"],
        title=data["title"],
        doi=normalize_doi(data.get("doi")),
        abstract=data.get("abstract"),
        year=data.get("year"),
        venue=data.get("venue"),
        authors=data.get("authors", []),
        external_ids=data.get("externalIds", {}),
        fields_of_study=data.get("fieldsOfStudy", []),
        citation_count=data.get("citationCount", 0),
    )

def paper_from_openalex(data: dict, debug: bool = True) -> Paper:
    authors = []

    for a in data.get("authorships", []):
        author = a.get("author", {})

        orcid = author.get("orcid")
        if orcid:
            # Normalize to bare ORCID iD (no URL)
            orcid = orcid.replace("https://orcid.org/", "").strip()

        authors.append(
            {
                "author_id": author.get("id"),  # OpenAlex author ID
                "name": author.get("display_name"),
                "orcid": orcid,  # may be None
            }
        )

    # --- Abstract handling ---
    abstract = reconstruct_abstract(
        data.get("abstract_inverted_index")
    )

    # --- DOI handling ---
    ids = data.get("ids", {}) or {}
    doi = normalize_doi(ids.get("doi"))

    if debug:
        paper_id = data.get("id")
        title = data.get("title")

        print(f"  [OpenAlex] {paper_id}")
        print(f"    Title: {title}")

        if doi:
            print(f"    DOI: {doi}")
        else:
            print("    DOI: <none>")

        if abstract:
            print(f"    Abstract: present ({len(abstract)} chars)")
        else:
            print("    Abstract: <none>")

    return Paper(
        paper_id=data["id"],  # OpenAlex work ID
        title=data["title"],
        doi=doi,
        abstract=abstract,
        year=data.get("publication_year"),
        venue=data.get("host_venue", {}).get("display_name"),
        authors=authors,
        external_ids=ids,
        fields_of_study=[
            c["display_name"] for c in data.get("concepts", [])
        ],
        citation_count=data.get("cited_by_count", 0),
    )


def normalize_string(title: str) -> str:
    if not title:
        return title

    # Remove BibTeX braces
    title = title.replace("{", "").replace("}", "")

    # Remove common LaTeX commands (very light touch)
    title = re.sub(r"\\[a-zA-Z]+", "", title)

    # Normalize whitespace
    title = re.sub(r"\s+", " ", title)

    return title.strip()


def normalize_doi(doi: str | None) -> str | None:
    if not doi:
        return None

    doi = doi.strip().lower()

    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if doi.startswith(prefix):
            doi = doi[len(prefix):]

    return doi or None

