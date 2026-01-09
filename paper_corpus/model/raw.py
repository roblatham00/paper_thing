from dataclasses import dataclass
from typing import Optional

@dataclass
class RawBibtexEntry:
    bibtex_key: str
    raw_bibtex: str
    title: Optional[str]
    year: Optional[int]
    doi: Optional[str]
    arxiv_id: Optional[str]
    abstract: Optional[str]
