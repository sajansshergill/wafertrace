"""Domain packs: each one is a schema.json plus a synthetic data generator."""
from pathlib import Path

from wafertrace_core.extract.base import Schema

DOMAINS_DIR = Path(__file__).parent


def load_schema(domain: str) -> Schema:
    return Schema.load(DOMAINS_DIR / domain / "schema.json")