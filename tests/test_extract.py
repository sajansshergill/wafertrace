from domains import load_schema
from domains.fab.generate_logs import generate_logs
from domains.microfinance.generate_notes import generate_notes
from wafertrace_core.extract.base import normalize_record, run_extractor
from wafertrace_core.extract.hybrid import HybridExtractor
from wafertrace_core.extract.llm_extractor import ground_ids, parse_json_reply
from wafertrace_core.extract.ner_extractor import NerExtractor
from wafertrace_core.extract.offline_llm import OfflineExtractor
from wafertrace_core.extract.regex_extractor import RegexExtractor
from wafertrace_core.eval.scorecard import outcome, score


def test_regex_reads_formal_fab_note():
    schema = load_schema("fab")
    text = "LOT-A3F21 WFR-7 step etch tool ETCH-07 CH-B defect edge-ring action hold"
    raw = RegexExtractor(schema).extract(text)
    got = normalize_record(schema, raw)
    assert got["lot_id"] == "LOT-A3F21"
    assert got["wafer_id"] == "WFR-07"
    assert got["tool"] == "ETCH-07"
    assert got["chamber"] == "CH-B"
    assert got["step"] == "etch"
    assert got["defect_type"] == "edge-ring"
    assert got["action"] == "hold"


def test_ner_reads_informal_fab_note():
    schema = load_schema("fab")
    text = "Shift note: lot A3F21, wafer 7, etch, etch tool 7, chamber B, edge ring, hold lot."
    got = normalize_record(schema, NerExtractor(schema).extract(text))
    assert got["lot_id"] == "LOT-A3F21"
    assert got["wafer_id"] == "WFR-07"
    assert got["tool"] == "ETCH-07"
    assert got["chamber"] == "CH-B"
    assert got["defect_type"] == "edge-ring"
    assert got["action"] == "hold"


def test_offline_and_hybrid_cover_informal_microfinance_note():
    schema = load_schema("microfinance")
    text = "Field note: borrower 1042, group 8, branch KSM, officer 14, farming, paid late, cash flow."
    offline = OfflineExtractor(schema)
    got = normalize_record(schema, offline.extract(text))
    assert got["borrower_id"] == "BOR-1042"
    assert got["group_id"] == "GRP-08"
    assert got["branch"] == "BR-KSM"
    assert got["officer"] == "OFF-14"
    assert got["purpose"] == "agriculture"
    assert got["issue"] == "late-payment"
    assert got["reason"] == "cash-flow"

    hybrid = HybridExtractor(schema, RegexExtractor(schema), offline)
    hybrid_got = normalize_record(schema, hybrid.extract(text))
    assert hybrid_got["borrower_id"] == "BOR-1042"


def test_hybrid_prefers_regex_id_when_formal():
    schema = load_schema("fab")
    text = "LOT-B2C11 WFR-03 step cmp CMP-02 CH-A defect scratch action rework"

    class FakeLLM:
        def extract(self, text):
            return {"lot_id": "LOT-ZZZZZ", "tool": "ETCH-01", "defect_type": "particle", "action": "scrap"}

    hybrid = HybridExtractor(schema, RegexExtractor(schema), FakeLLM())
    raw = hybrid.extract(text)
    assert raw["lot_id"] == "LOT-B2C11"
    assert raw["tool"] == "CMP-02"
    assert raw["defect_type"] == "particle"


def test_llm_helpers_parse_and_ground_ids():
    schema = load_schema("fab")
    parsed = parse_json_reply('Sure.\n{"lot_id": "LOT-A3F21", "tool": "ETCH-99"}\n')
    assert parsed["lot_id"] == "LOT-A3F21"
    grounded, dropped = ground_ids(parsed, "Lot LOT-A3F21 on ETCH-07", schema)
    assert grounded["lot_id"] == "LOT-A3F21"
    assert grounded["tool"] is None
    assert "tool" in dropped


def test_scorecard_counts_error_types():
    assert outcome("ETCH-07", "ETCH-07") == "tp"
    assert outcome("ETCH-07", None) == "missed"
    assert outcome(None, "ETCH-07") == "spurious"
    assert outcome("ETCH-07", "ETCH-01") == "wrong_value"
    frame = score(
        [{"tool": "ETCH-07"}, {"tool": None}],
        [{"tool": "ETCH-07"}, {"tool": "ETCH-01"}],
        ["tool"],
    )
    assert frame.loc["tool", "tp"] == 1
    assert frame.loc["tool", "spurious"] == 1


def test_generated_notes_are_labeled_synthetic():
    fab = generate_logs(n=8, seed=1)
    mfi = generate_notes(n=8, seed=1)
    assert all(r["synthetic"] for r in fab + mfi)
    assert fab[0]["gold"]["lot_id"].startswith("LOT-")
    schema = load_schema("fab")
    preds = run_extractor(RegexExtractor(schema), [r["text"] for r in fab if r["style"] == "formal"] or [fab[0]["text"]], schema)
    assert preds
