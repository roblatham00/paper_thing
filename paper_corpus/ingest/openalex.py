import requests

BASE_URL = "https://api.openalex.org/works"

class OpenAlexClient:
    def __init__(self, email: str | None = None):
        self.session = requests.Session()
        headers = {
            "User-Agent": "paper-corpus/0.1"
        }
        if email:
            headers["From"] = email  # polite, recommended
        self.session.headers.update(headers)

    def get_work_by_doi(self, doi: str) -> dict | None:
        doi = doi.lower().replace("https://doi.org/", "").strip()
        r = self.session.get(f"{BASE_URL}/doi:{doi}")
        return r.json() if r.status_code == 200 else None

    def search_by_title(self, title: str, year: int | None = None) -> dict | None:
        params = {
            "search": title,
            "per-page": 1
        }
        if year:
            params["filter"] = f"publication_year:{year}"

        r = self.session.get(BASE_URL, params=params)
        if r.status_code != 200:
            return None

        results = r.json().get("results", [])
        return results[0] if results else None

def reconstruct_abstract(inv_index: dict | None) -> str | None:
    if not inv_index:
        return None

    words = {}
    for word, positions in inv_index.items():
        for pos in positions:
            words[pos] = word

    return " ".join(words[i] for i in sorted(words))

def extract_references(work: dict) -> list[str]:
    """
    Extract referenced OpenAlex work IDs from a work record.
    """
    refs = []
    for rid in work.get("referenced_works", []):
        # Normalize to OpenAlex ID form you already use
        refs.append(rid)
    return refs

