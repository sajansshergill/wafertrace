"""World Bank Indicators API: the same data as JSON or XML. Both parsers return identical rows."""
from __future__ import annotations

import pandas as pd
from lxml import etree

from .base import ApiClient

WB_URL = "https://api.worldbank.org/v2"
WB_NS = {"wb": "http://www.worldbank.org"}

# Indicators useful for microfinance context
INDICATORS = {
    "FX.OWN.TOTL.ZS": "Account ownership (% of age 15+)",
    "FS.AST.PRVT.GD.ZS": "Domestic credit to private sector (% of GDP)",
    "SI.POV.DDAY": "Poverty headcount ratio at the international poverty line (%)",
}


def parse_json(payload: list) -> tuple[list[dict], int]:
    """JSON comes as [metadata, rows]. An error comes back as a single message object."""
    if len(payload) < 2:
        raise ValueError(f"World Bank API error: {payload[0]}")
    meta, data = payload[0], payload[1] or []
    rows = [
        {
            "country": d["country"]["value"],
            "iso3": d["countryiso3code"],
            "indicator": d["indicator"]["id"],
            "year": int(d["date"]),
            "value": d["value"],
        }
        for d in data
    ]
    return rows, int(meta["pages"])


def parse_xml(xml_bytes: bytes) -> tuple[list[dict], int]:
    root = etree.fromstring(xml_bytes)
    rows = []
    for d in root.findall("wb:data", WB_NS):
        value = d.findtext("wb:value", namespaces=WB_NS)
        rows.append(
            {
                "country": d.findtext("wb:country", namespaces=WB_NS),
                "iso3": d.findtext("wb:countryiso3code", namespaces=WB_NS),
                "indicator": d.find("wb:indicator", WB_NS).get("id"),
                "year": int(d.findtext("wb:date", namespaces=WB_NS)),
                "value": float(value) if value else None,
            }
        )
    return rows, int(root.get("pages", "1"))


def fetch_indicator(
    indicator: str,
    countries=("KEN", "UGA", "TZA", "IND", "BGD", "PHL"),
    date: str = "2011:2024",
    fmt: str = "json",
) -> pd.DataFrame:
    client = ApiClient(WB_URL, min_interval=0.2)
    path = f"country/{';'.join(countries)}/indicator/{indicator}"
    rows: list[dict] = []
    page, pages = 1, 1
    while page <= pages:
        params = {"date": date, "per_page": 500, "page": page}
        if fmt == "json":
            params["format"] = "json"
            batch, pages = parse_json(client.get(path, params).json())
        else:  # XML is the API's default format
            batch, pages = parse_xml(client.get(path, params).content)
        rows.extend(batch)
        page += 1
    return pd.DataFrame(rows).dropna(subset=["value"])