"""LLM extraction with a JSON schema prompt, a reply cache and an ID guardrail.

IDs are requested VERBATIM (exactly as written in the note). That lets the
guardrail check that every ID actually appears in the source text, which
catches invented IDs, the most dangerous LLM failure in this pipeline.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

from .base import Schema

SYSTEM = (
    "You extract structured fields from short operational notes. "
    "Reply with one JSON object and nothing else."
)


def build_prompt(schema: Schema, text: str, examples: list[dict] | None = None) -> str:
    lines = [f"Domain: {schema.domain}", "Fields:"]
    for field, spec in schema.fields.items():
        desc = spec.get("description", "")
        if spec["type"] == "id":
            lines.append(f"- {field}: {desc} Copy it exactly as written in the note, or null if absent.")
        else:
            lines.append(f"- {field}: {desc} One of {schema.allowed_values(field)}, or null if not stated.")
    for ex in examples or []:  # few-shot examples: {"text": ..., "raw": {...}}
        lines += ["", f"Note: {ex['text']}", f"JSON: {json.dumps(ex['raw'])}"]
    lines += ["", f"Note: {text}", "JSON:"]
    return "\n".join(lines)


def parse_json_reply(reply: str) -> dict:
    match = re.search(r"\{.*\}", reply, re.S)
    if not match:
        return {}
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def ground_ids(raw: dict, text: str, schema: Schema) -> tuple[dict, list[str]]:
    """Guardrail: drop any ID the model returned that isn't in the note."""
    haystack = " ".join(text.lower().split())
    out, dropped = dict(raw), []
    for field in schema.id_fields:
        value = out.get(field)
        if value and " ".join(str(value).lower().split()) not in haystack:
            out[field] = None
            dropped.append(field)
    return out, dropped


class LLMExtractor:
    name = "llm"

    def __init__(
        self,
        schema: Schema,
        model: str | None = None,
        client=None,
        examples: list[dict] | None = None,
        guardrail: bool = True,
        cache_path: str | Path | None = "data/llm_cache.json",
    ):
        if client is None:
            import anthropic

            client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
        self.client = client
        self.schema = schema
        self.model = model or os.environ.get("WAFERTRACE_LLM_MODEL", "claude-sonnet-5-5")
        self.examples = examples or []
        self.guardrail = guardrail
        self.dropped_ids = 0  # how often the guardrail fired
        self.cache_path = Path(cache_path) if cache_path else None
        self._cache = json.loads(self.cache_path.read_text()) if self.cache_path and self.cache_path.exists() else {}

    def _complete(self, prompt: str) -> str:
        key = hashlib.sha256(f"{self.model}\n{prompt}".encode()).hexdigest()
        if key in self._cache:  # don't pay twice for the same note
            return self._cache[key]
        resp = self.client.messages.create(
            model=self.model,
            max_tokens=400,
            system=SYSTEM,
            messages=[{"role": "user", "content": prompt}],
        )
        reply = "".join(block.text for block in resp.content if block.type == "text")
        self._cache[key] = reply
        if self.cache_path:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(json.dumps(self._cache))
        return reply

    def extract(self, text: str) -> dict[str, str | None]:
        reply = self._complete(build_prompt(self.schema, text, self.examples))
        data = parse_json_reply(reply)
        raw = {f: data.get(f) for f in self.schema.fields}
        if self.guardrail:
            raw, dropped = ground_ids(raw, text, self.schema)
            self.dropped_ids += len(dropped)
        return raw