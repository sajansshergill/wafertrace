"""Offline stand-in for the LLM extractor.

Used when ANTHROPIC_API_KEY is absent, so the scorecard, hybrid path and demo
still run. It handles the informal phrasing the strict regex misses, and it
returns values as they appear in the note. It is not a language model.
"""
from __future__ import annotations

import re

from .base import Schema

_INFORMAL_IDS = {
    "lot_id": re.compile(r"\b(?:lot\s+)?([A-Z]\d[A-Z]\d{2})\b", re.I),
    "wafer_id": re.compile(r"\b(?:wafer\s+(\d{1,2})|W(\d{1,2})|WFR-(\d{1,2}))\b", re.I),
    "tool": re.compile(
        r"\b(?:(ETCH|LITHO|CMP|CVD|IMP|DEP)-\d{1,2}|(etch|litho|cmp|cvd|imp|dep)\s+(?:tool\s+)?(\d{1,2}))\b",
        re.I,
    ),
    "chamber": re.compile(r"\b(?:CH-([A-D])|chamber\s+([A-D])|ch\.\s*([A-D]))\b", re.I),
    "borrower_id": re.compile(r"\b(?:BOR-(\d{3,5})|borrower\s+(\d{3,5})|BRW(\d{3,5}))\b", re.I),
    "group_id": re.compile(r"\b(?:GRP-(\d{1,3})|group\s+(\d{1,3}))\b", re.I),
    "branch": re.compile(r"\b(?:BR-([A-Z]{3})|branch\s+([A-Z]{3}))\b", re.I),
    "officer": re.compile(r"\b(?:OFF-(\d{1,3})|officer\s+(\d{1,3}))\b", re.I),
}


def _category_hit(text: str, synonyms: dict[str, list[str]]) -> str | None:
    low = text.lower()
    best = None
    best_len = -1
    for label, alts in synonyms.items():
        for phrase in [label, *alts]:
            if re.search(r"\b" + re.escape(phrase.lower()) + r"\b", low) and len(phrase) > best_len:
                best = phrase
                best_len = len(phrase)
                best_label = label
    if best is None:
        return None
    return best_label


class OfflineExtractor:
    name = "llm-offline"

    def __init__(self, schema: Schema):
        self.schema = schema

    def extract(self, text: str) -> dict[str, str | None]:
        out: dict[str, str | None] = {}
        for field, spec in self.schema.fields.items():
            if spec["type"] == "id":
                pattern = _INFORMAL_IDS.get(field)
                match = pattern.search(text) if pattern else None
                out[field] = match.group(0) if match else None
            else:
                out[field] = _category_hit(text, spec.get("synonyms", {}))
        return out
