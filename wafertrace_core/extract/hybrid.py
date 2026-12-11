"""Hybrid: regex for IDs when it finds them (exact, free), the LLM for everything else."""
from __future__ import annotations

from .base import Schema


class HybridExtractor:
    name = "hybrid"

    def __init__(self, schema: Schema, regex, llm):
        self.schema = schema
        self.regex = regex
        self.llm = llm

    def extract(self, text: str) -> dict[str, str | None]:
        rx = self.regex.extract(text)
        llm = self.llm.extract(text)
        return {
            f: (rx.get(f) or llm.get(f)) if f in self.schema.id_fields else llm.get(f)
            for f in self.schema.fields
        }