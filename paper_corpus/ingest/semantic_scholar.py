import requests

BASE_URL = "https://api.semanticscholar.org/graph/v1"
FIELDS = (
    "title,abstract,year,venue,authors,"
    "externalIds,fieldsOfStudy,citationCount"
)

class SemanticScholarClient:
    def __init__(self, api_key: str|None):
        self.session = requests.Session()
        if api_key:
            self.session.headers.update({"x-api-key": api_key,
                                         "User-Agent": "paper-corpus/0.1 (contact: rross@anl.gov)"})
        else:
            self.session.headers.update({"User-Agent": "paper-corpus/0.1 (contact: rross@anl.gov)"})


    def get_paper_by_doi(self, doi: str):
        r = self.session.get(
            f"{BASE_URL}/paper/DOI:{doi}",
            params={"fields": FIELDS}
        )
        return r.json() if r.status_code == 200 else None

    def search_by_title(self, title: str, year=None):
        params = {"query": title, "limit": 1, "fields": FIELDS}
        if year:
            params["year"] = year
        r = self.session.get(f"{BASE_URL}/paper/search", params=params)
        if r.status_code != 200:
            print("  ERROR:",r.text)
            return None
        data = r.json()
        return data["data"][0] if data.get("data") else None
