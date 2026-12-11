"""arXiv API: returns Atom XML. We page through results and flatten them into a table."""
from __future__ import annotations

import pandas as pd
from lxml import etree

from .base import ApiClient

ARXIV_URL = "https://export.arxiv.org/api/query"

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "opensearch": "http://a9.com/-/spec/opensearch/1.1/",
    "arxiv": "http://arxiv.org/schemas/atom",
}


def _clean(text: str | None) -> str:
    return " ".join((text or "").split())  # titles and abstracts contain line breaks


def parse_feed(xml_bytes: bytes) -> tuple[list[dict], int]:
    """One page of Atom XML -> (rows, total results available)."""
    root = etree.fromstring(xml_bytes)
    total = int(root.findtext("opensearch:totalResults", default="0", namespaces=NS))

    rows = []
    for entry in root.findall("atom:entry", NS):
        primary = entry.find("arxiv:primary_category", NS)
        rows.append(
            {
                "arxiv_id": _clean(entry.findtext("atom:id", namespaces=NS)).rsplit("/", 1)[-1],
                "title": _clean(entry.findtext("atom:title", namespaces=NS)),
                "summary": _clean(entry.findtext("atom:summary", namespaces=NS)),
                "published": entry.findtext("atom:published", namespaces=NS),
                "authors": [a.findtext("atom:name", namespaces=NS) for a in entry.findall("atom:author", NS)],
                "categories": [c.get("term") for c in entry.findall("atom:category", NS)],
                "primary_category": primary.get("term") if primary is not None else None,
            }
        )
    return rows, total


def search(query: str, max_results: int = 200, page_size: int = 50) -> pd.DataFrame:
    """Example query: 'all:"wafer map" AND all:defect'"""
    client = ApiClient(ARXIV_URL, min_interval=3.0)  # arXiv asks for ~3s between calls
    rows: list[dict] = []
    start = 0
    while start < max_results:
        resp = client.get(
            params={
                "search_query": query,
                "start": start,
                "max_results": min(page_size, max_results - start),
                "sortBy": "submittedDate",
                "sortOrder": "descending",
            }
        )
        page, total = parse_feed(resp.content)
        if not page:
            break
        rows.extend(page)
        start += len(page)
        if start >= total:
            break

    df = pd.DataFrame(rows)
    if not df.empty:
        df["published"] = pd.to_datetime(df["published"])
    return df