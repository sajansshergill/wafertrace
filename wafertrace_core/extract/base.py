"""Shared pieces for every extractor: the schema, normalization and batch runs.

Extractors return RAW values: IDs exactly as written in the text ("etch tool 7"),
categories as labels. normalize_record() turns raw values into canonical ones
("ETCH-07") so every method is scored the same way.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass
class Schema:
    domain: str
    fields: dict[str, dict]

    @classmethod
    def load(cls, path: str | Path) -> "Schema":
        data = json.loads(Path(path).read_text())
        return cls(domain=data["domain"], fields=data["fields"])

    @property
    def id_fields(self) -> list[str]:
        return [f for f, spec in self.fields.items() if spec["type"] == "id"]

    @property
    def category_fields(self) -> list[str]:
        return [f for f, spec in self.fields.items() if spec["type"] == "category"]

    def allowed_values(self, field: str) -> list[str]:
        return list(self.fields[field].get("synonyms", {}))


class Extractor(Protocol):
    name: str

    def extract(self, text: str) -> dict[str, str | None]: ...


def normalize_value(spec: dict, value) -> str | None:
    if value is None:
        return None
    v = " ".join(str(value).split())
    if not v or v.lower() in {"null", "none"} and spec["type"] == "id":
        return None

    canon = spec.get("canonical")
    if canon:  # ID field: rebuild the canonical form from the captured parts
        m = re.search(canon["pattern"], v, re.I)
        if not m:
            return v.upper()
        pad = canon.get("pad", 0)
        parts = [g.zfill(pad) if g.isdigit() else g.upper() for g in m.groups() if g is not None]
        return canon["template"].format(*parts)

    synonyms = spec.get("synonyms")
    if synonyms:  # category field: map any known phrasing to its label
        low = v.lower()
        for label, alts in synonyms.items():
            if low == label or low in (a.lower() for a in alts):
                return label
        return low  # unknown label: kept, and scored as wrong
    return v


def normalize_record(schema: Schema, raw: dict) -> dict:
    return {f: normalize_value(spec, raw.get(f)) for f, spec in schema.fields.items()}


def run_extractor(extractor: Extractor, texts: list[str], schema: Schema) -> list[dict]:
    return [normalize_record(schema, extractor.extract(t)) for t in texts]