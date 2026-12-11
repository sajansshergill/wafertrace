"""Regex baseline: strict patterns for IDs, a phrase list for categories.

Fast and exact on well-formed text, blind to anything it wasn't told about.
"""
from __future__ import annotations

import re

from .base import Schema


def _phrase_regex(synonyms: dict[str, list[str]]) -> tuple[re.Pattern, dict[str, str]]:
    lookup: dict[str, str] = {}
    for label, alts in synonyms.items():
        lookup[label.lower()] = label
        for alt in alts:
            lookup[alt.lower()] = label
    # Longest phrases first so "edge-loc" wins over "loc"
    phrases = sorted(lookup, key=len, reverse=True)
    pattern = re.compile(r"\b(?:" + "|".join(re.escape(p) for p in phrases) + r")\b", re.I)
    return pattern, lookup


class RegexExtractor:
    name = "regex"

    def __init__(self, schema: Schema):
        self.schema = schema
        self._ids = {f: re.compile(schema.fields[f]["pattern"]) for f in schema.id_fields}
        self._cats = {f: _phrase_regex(schema.fields[f]["synonyms"]) for f in schema.category_fields}

    def extract(self, text: str) -> dict[str, str | None]:
        out: dict[str, str | None] = {}
        for field, pattern in self._ids.items():
            m = pattern.search(text)
            out[field] = m.group(0) if m else None
        for field, (pattern, lookup) in self._cats.items():
            m = pattern.search(text)
            out[field] = lookup[" ".join(m.group(0).lower().split())] if m else None
        return out