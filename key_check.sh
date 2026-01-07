curl -v \
  -H "x-api-key: $SEMANTIC_SCHOLAR_API_KEY" \
  -H "User-Agent: paper-corpus/0.1 (mailto:you@example.com)" \
  "https://api.semanticscholar.org/graph/v1/paper/search?query=darshan&limit=1&fields=paperId,title"

