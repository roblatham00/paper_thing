from dataclasses import dataclass
from typing import List, Dict

@dataclass
class Paper:
    paper_id: str
    title: str
    doi: str | None
    abstract: str | None
    year: int | None
    venue: str | None
    authors: List[Dict]
    external_ids: Dict[str, str]
    fields_of_study: List[str]
    citation_count: int
