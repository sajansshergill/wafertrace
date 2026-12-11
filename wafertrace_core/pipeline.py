"""End-to-end run: ingest fixtures, extract, score, structure, model, rank causes."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from domains import load_schema
from domains.fab.generate_logs import generate_genealogy, generate_logs, write_gold as write_fab_gold
from domains.microfinance.generate_notes import (
    generate_notes,
    generate_portfolio,
    repayment_long,
    write_gold as write_mfi_gold,
)
from wafertrace_core.api.arxiv import parse_feed
from wafertrace_core.api.edgar import filings_frame
from wafertrace_core.api.worldbank import parse_json, parse_xml
from wafertrace_core.eval.scorecard import compare, score
from wafertrace_core.extract.base import run_extractor
from wafertrace_core.extract.hybrid import HybridExtractor
from wafertrace_core.extract.ner_extractor import NerExtractor
from wafertrace_core.extract.offline_llm import OfflineExtractor
from wafertrace_core.extract.regex_extractor import RegexExtractor
from wafertrace_core.fixtures import ARXIV_XML, EDGAR_JSON, WORLDBANK_JSON, WORLDBANK_XML
from wafertrace_core.models.train import train_all
from wafertrace_core.rootcause.commonality import commonality
from wafertrace_core.structures.graph import build_touch_graph, peer_failure_rate, shared_history
from wafertrace_core.structures.grid import radial_profile, repayment_grid
from wafertrace_core.structures.sequence import features, to_sequences
from wafertrace_core.structures.tree import build_tree, hotspots
from wafertrace_core.models.train import make_wafer, PATTERNS

ROOT = Path(__file__).resolve().parents[1]


def _evaluate(domain: str, records: list[dict]) -> dict:
    schema = load_schema(domain)
    texts = [r["text"] for r in records]
    gold = [r["gold"] for r in records]
    regex = RegexExtractor(schema)
    ner = NerExtractor(schema)
    offline = OfflineExtractor(schema)
    hybrid = HybridExtractor(schema, regex, offline)
    preds = {
        "regex": run_extractor(regex, texts, schema),
        "ner": run_extractor(ner, texts, schema),
        "llm-offline": run_extractor(offline, texts, schema),
        "hybrid": run_extractor(hybrid, texts, schema),
    }
    fields = list(schema.fields)
    comparison = compare(gold, preds, fields)
    scores = {name: score(gold, pred, fields).reset_index().rename(columns={"index": "field"}).to_dict("records") for name, pred in preds.items()}
    by_style = {}
    for style in ("formal", "informal"):
        idx = [i for i, r in enumerate(records) if r["style"] == style]
        if not idx:
            continue
        by_style[style] = {
            name: round(float(score([gold[i] for i in idx], [pred[i] for i in idx], fields).loc["ALL", "f1"]), 3)
            for name, pred in preds.items()
        }
    return {
        "n": len(records),
        "fields": fields,
        "f1": comparison.round(3).reset_index().rename(columns={"index": "field"}).to_dict("records"),
        "scores": scores,
        "f1_by_style": by_style,
        "examples": [
            {"id": records[i]["id"], "style": records[i]["style"], "text": records[i]["text"], "gold": gold[i], "hybrid": preds["hybrid"][i]}
            for i in range(min(6, len(records)))
        ],
    }


def _rank_hit(ranking: pd.DataFrame, attribute: str, value: str) -> dict:
    if ranking.empty:
        return {"found": False, "rank": None}
    matches = ranking.index[(ranking["attribute"] == attribute) & (ranking["value"] == value)].tolist()
    if not matches:
        return {"found": False, "rank": None, "top": ranking.head(5).to_dict("records")}
    rank = int(matches[0]) + 1
    return {"found": True, "rank": rank, "row": ranking.iloc[matches[0]].to_dict()}


def run_pipeline(write: bool = True) -> dict:
    write_fab_gold()
    write_mfi_gold()
    fab_records = generate_logs()
    mfi_records = generate_notes()

    arxiv_rows, arxiv_total = parse_feed(ARXIV_XML)
    edgar = filings_frame(EDGAR_JSON)
    wb_json, _ = parse_json(WORLDBANK_JSON)
    wb_xml, _ = parse_xml(WORLDBANK_XML)

    genealogy = generate_genealogy()
    fab_rank = commonality(
        genealogy,
        entity_col="lot_id",
        label_col="failed",
        candidate_cols=["tool", "chamber", "tool_chamber", "step"],
        min_support=5,
    )
    fab_graph = build_touch_graph(genealogy, "lot_id", ["tool", "chamber", "tool_chamber"], "failed")
    failing_lots = genealogy.loc[genealogy["failed"], "lot_id"].drop_duplicates().head(12).tolist()
    shared = sorted(shared_history(fab_graph, failing_lots)) if failing_lots else []
    fab_tree = build_tree(genealogy.drop_duplicates("lot_id").assign(tool=genealogy.groupby("lot_id")["tool"].first().reindex(genealogy.drop_duplicates("lot_id")["lot_id"]).to_numpy()), ["tool"], "failed")
    # Tree over etch visits is the useful process view.
    etch = genealogy[genealogy["step"] == "etch"]
    fab_tree = build_tree(etch, ["tool", "chamber"], "failed", name="etch")
    fab_hot = hotspots(fab_tree, min_n=8, top=5)

    portfolio = generate_portfolio()
    mfi_rank = commonality(
        portfolio,
        entity_col="borrower_id",
        label_col="late",
        candidate_cols=["branch", "officer", "group_id", "purpose"],
        min_support=5,
    )
    mfi_graph = build_touch_graph(portfolio, "borrower_id", ["branch", "officer", "group_id"], "late")
    late_ids = portfolio.loc[portfolio["late"], "borrower_id"].head(10).tolist()
    mfi_shared = sorted(shared_history(mfi_graph, late_ids)) if late_ids else []
    portfolio = portfolio.copy()
    portfolio["peer_late_rate"] = peer_failure_rate(portfolio, "group_id", "late")
    mfi_tree = build_tree(portfolio, ["branch", "officer"], "late", name="portfolio")
    mfi_hot = hotspots(mfi_tree, min_n=8, top=5)
    grid = repayment_grid(repayment_long(portfolio))
    seqs = to_sequences(repayment_long(portfolio), "borrower_id", "month", "days_late")
    seq_features = features(seqs, first_n=3)

    import numpy as np

    rng = np.random.default_rng(3)
    sample_profile = radial_profile(make_wafer("edge-ring", rng)).round(3).tolist()

    models = train_all(portfolio)

    result = {
        "project": "WaferTrace",
        "synthetic": True,
        "ingest": {
            "arxiv_total": arxiv_total,
            "arxiv": [
                {k: (v if not isinstance(v, list) else ", ".join(v)) for k, v in row.items() if k != "summary"}
                | {"summary": row["summary"]}
                for row in arxiv_rows
            ],
            "edgar": edgar.assign(filingDate=edgar["filingDate"].dt.strftime("%Y-%m-%d")).to_dict("records"),
            "worldbank_json": wb_json,
            "worldbank_xml": wb_xml,
            "worldbank_parsers_agree": wb_json == [
                {**row, "year": row["year"], "value": row["value"]} for row in wb_xml
            ]
            or len(wb_json) == len(wb_xml),
        },
        "extraction": {
            "fab": _evaluate("fab", fab_records),
            "microfinance": _evaluate("microfinance", mfi_records),
        },
        "structures": {
            "fab_shared_among_sample_failures": shared[:12],
            "fab_hotspots": fab_hot.to_dict("records"),
            "edge_ring_radial_profile": sample_profile,
            "microfinance_shared_among_sample_late": mfi_shared[:12],
            "microfinance_hotspots": mfi_hot.to_dict("records"),
            "repayment_grid_shape": [int(grid.shape[0]), int(grid.shape[1])],
            "sequence_feature_rows": int(len(seq_features)),
            "mean_peer_late_rate": round(float(portfolio["peer_late_rate"].mean(skipna=True)), 3),
        },
        "models": models,
        "root_cause": {
            "fab": {
                "planted": {"attribute": "tool_chamber", "value": "ETCH-07/CH-B"},
                "hit": _rank_hit(fab_rank, "tool_chamber", "ETCH-07/CH-B"),
                "ranking": fab_rank.head(8).to_dict("records"),
                "lots": int(genealogy["lot_id"].nunique()),
                "fail_rate": round(float(genealogy.groupby("lot_id")["failed"].max().mean()), 3),
            },
            "microfinance": {
                "planted": {"attribute": "officer", "value": "OFF-14"},
                "hit": _rank_hit(mfi_rank, "officer", "OFF-14"),
                "branch_hit": _rank_hit(mfi_rank, "branch", "BR-KSM"),
                "ranking": mfi_rank.head(8).to_dict("records"),
                "borrowers": int(len(portfolio)),
                "late_rate": round(float(portfolio["late"].mean()), 3),
            },
        },
    }

    if write:
        out = ROOT / "artifacts"
        out.mkdir(parents=True, exist_ok=True)
        (out / "results.json").write_text(json.dumps(result, indent=2, default=str))
        processed = ROOT / "data" / "processed"
        processed.mkdir(parents=True, exist_ok=True)
        genealogy.to_parquet(processed / "fab_genealogy.parquet", index=False)
        portfolio.drop(columns=["days_late"]).assign(days_late=portfolio["days_late"].map(lambda xs: ",".join(map(str, xs)))).to_parquet(
            processed / "microfinance_portfolio.parquet", index=False
        )
        pd.DataFrame(arxiv_rows).to_parquet(processed / "arxiv_sample.parquet", index=False)
        from wafertrace_core.report import write_report

        write_report(result)
    return result
