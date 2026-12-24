import asyncio
import httpx

async def discover(query: str, limit: int = 10):
    limit = max(1, min(limit, 25))
    headers = {"User-Agent": "ZERO-BOOK-ENGINE/0.4 (research metadata discovery)"}
    async with httpx.AsyncClient(timeout=20, headers=headers) as client:
        async def openalex():
            url = "https://api.openalex.org/works"
            r = await client.get(url, params={"search": query, "per-page": limit})
            r.raise_for_status()
            out = []
            for item in r.json().get("results", []):
                authors = [a.get("author", {}).get("display_name", "") for a in item.get("authorships", [])[:5]]
                out.append({
                    "title": item.get("title") or "Untitled",
                    "year": item.get("publication_year"),
                    "authors": authors,
                    "doi": item.get("doi"),
                    "source": "OpenAlex",
                    "cited_by": item.get("cited_by_count", 0),
                    "url": item.get("doi") or item.get("id")
                })
            return out
        async def crossref():
            url = "https://api.crossref.org/works"
            r = await client.get(url, params={"query": query, "rows": limit})
            r.raise_for_status()
            out = []
            for item in r.json().get("message", {}).get("items", []):
                title = (item.get("title") or ["Untitled"])[0]
                authors = [(" ".join(filter(None, [a.get("given"), a.get("family")]))) for a in item.get("author", [])[:5]]
                doi = item.get("DOI")
                date = item.get("published-print") or item.get("published-online") or item.get("created") or {}
                parts = date.get("date-parts", [[None]])[0]
                out.append({
                    "title": title,
                    "year": parts[0] if parts else None,
                    "authors": authors,
                    "doi": f"https://doi.org/{doi}" if doi else None,
                    "source": "Crossref",
                    "cited_by": None,
                    "url": f"https://doi.org/{doi}" if doi else item.get("URL")
                })
            return out
        results = await asyncio.gather(openalex(), crossref(), return_exceptions=True)
    merged, seen = [], set()
    errors = []
    for result in results:
        if isinstance(result, Exception):
            errors.append(str(result))
            continue
        for item in result:
            key = (item["title"] or "").strip().lower()
            if key and key not in seen:
                seen.add(key)
                merged.append(item)
    return {"query": query, "results": merged[:limit*2], "warnings": errors}
