"""Rule-based NER with spaCy's EntityRuler.

Works on tokens instead of raw characters, so it copes with informal forms like
"etch tool 7" or "ch. B". Patterns live in each domain's schema.json.
No model download needed: it runs on spacy.blank("en").
"""
from __future__ import annotations

from .base import Schema


class NerExtractor:
    name = "ner"

    def __init__(self, schema: Schema):
        import spacy

        self.schema = schema
        self.nlp = spacy.blank("en")
        ruler = self.nlp.add_pipe("entity_ruler", config={"phrase_matcher_attr": "LOWER"})

        patterns = []
        for field, spec in schema.fields.items():
            label = field.upper()
            for token_pattern in spec.get("ner_patterns", []):
                patterns.append({"label": label, "pattern": token_pattern})
            for canonical, alts in spec.get("synonyms", {}).items():
                for phrase in [canonical, *alts]:
                    # "id" lets us map the matched phrase back to its label
                    patterns.append({"label": label, "pattern": phrase, "id": canonical})
        ruler.add_patterns(patterns)

    def extract(self, text: str) -> dict[str, str | None]:
        doc = self.nlp(text)
        out: dict[str, str | None] = {f: None for f in self.schema.fields}
        for ent in doc.ents:  # in text order: keep the first hit per field
            field = ent.label_.lower()
            if out.get(field) is None:
                is_category = self.schema.fields[field]["type"] == "category"
                out[field] = ent.ent_id_ if is_category and ent.ent_id_ else ent.text
        return out