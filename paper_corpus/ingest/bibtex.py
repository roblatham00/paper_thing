import bibtexparser
from paper_corpus.model.raw import RawBibtexEntry

def parse_bibtex_file(path: str):
    with open(path) as f:
        db = bibtexparser.load(f)

    entries = []
    for e in db.entries:
        entries.append(
            RawBibtexEntry(
                bibtex_key=e.get("ID"),
                raw_bibtex=str(e),
                title=e.get("title"),
                year=int(e["year"]) if "year" in e else None,
                doi=e.get("doi"),
                arxiv_id=e.get("eprint"),
            )
        )
    return entries
