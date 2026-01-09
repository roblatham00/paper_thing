import re
import bibtexparser
from bibtexparser.bparser import BibTexParser
from paper_corpus.model.raw import RawBibtexEntry


_WS_RE = re.compile(r"\s+")


def _clean_bibtex_field(value: str | None) -> str | None:
    """
    Normalize a bibtex field value:
      - strip leading/trailing whitespace
      - remove one layer of surrounding braces or quotes
      - collapse internal whitespace
    """
    if value is None:
        return None

    v = value.strip()
    if not v:
        return None

    # Remove a single outer layer of braces or quotes if present
    if (v.startswith("{") and v.endswith("}")) or (v.startswith('"') and v.endswith('"')):
        v = v[1:-1].strip()

    # Collapse whitespace (including newlines)
    v = _WS_RE.sub(" ", v).strip()
    return v or None


def parse_bibtex_file(path: str):
    # Use a parser that keeps common strings and preserves nonstandard fields like "abstract"
    parser = BibTexParser(common_strings=True)

    with open(path, encoding="utf-8") as f:
        db = bibtexparser.load(f, parser=parser)

    entries: list[RawBibtexEntry] = []
    for e in db.entries:
        # Year can be missing or non-integer (e.g., "in press")
        year = None
        if "year" in e and e["year"]:
            try:
                year = int(str(e["year"]).strip())
            except ValueError:
                year = None

        # Prefer "abstract"; fall back to other occasionally-used bibtex fields
        abstract = (
            e.get("abstract")
            # or e.get("annote")   # sometimes used for extended notes/abstract-like text
            # or e.get("note")     # last-resort fallback
        )

        entries.append(
            RawBibtexEntry(
                bibtex_key=e.get("ID"),
                raw_bibtex=str(e),
                title=_clean_bibtex_field(e.get("title")),
                year=year,
                doi=_clean_bibtex_field(e.get("doi")),
                arxiv_id=_clean_bibtex_field(e.get("eprint")),
                abstract=_clean_bibtex_field(abstract),
            )
        )

    return entries

