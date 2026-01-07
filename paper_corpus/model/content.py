from dataclasses import dataclass

@dataclass
class ContentUnit:
    unit_id: str
    paper_id: str
    section_id: str
    type: str
    text: str
    source: str
