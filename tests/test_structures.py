import numpy as np
import pandas as pd

from domains.fab.generate_logs import generate_genealogy
from domains.microfinance.generate_notes import generate_portfolio, repayment_long
from wafertrace_core.models.train import make_wafer, train_wafer_model
from wafertrace_core.rootcause.commonality import commonality
from wafertrace_core.structures.graph import build_touch_graph, peer_failure_rate, shared_history
from wafertrace_core.structures.grid import FAIL, radial_profile, repayment_grid, resize_nearest
from wafertrace_core.structures.sequence import features, pad, summarize, to_sequences
from wafertrace_core.structures.tree import build_tree, hotspots


def test_grid_resize_and_edge_ring_profile():
    wafer = make_wafer("edge-ring", np.random.default_rng(0), size=40)
    small = resize_nearest(wafer, 16)
    assert small.shape == (16, 16)
    profile = radial_profile(wafer, bins=5)
    assert profile[-1] > profile[0]


def test_repayment_grid_and_sequences():
    portfolio = generate_portfolio(n_borrowers=24, seed=2)
    long_df = repayment_long(portfolio)
    grid = repayment_grid(long_df)
    assert grid.shape[1] == 6
    seqs = to_sequences(long_df, "borrower_id", "month", "days_late")
    keys, arr = pad(seqs, maxlen=6)
    assert arr.shape == (len(keys), 6)
    summary = summarize(next(iter(seqs.values())))
    assert set(summary) == {"mean", "std", "max", "last", "slope"}
    feat = features(seqs, first_n=3)
    assert len(feat) == len(seqs)


def test_graph_shared_history_and_peer_rate():
    df = pd.DataFrame(
        {
            "lot_id": ["L1", "L2", "L3"],
            "tool": ["ETCH-07", "ETCH-07", "ETCH-01"],
            "chamber": ["CH-B", "CH-B", "CH-A"],
            "failed": [True, True, False],
        }
    )
    graph = build_touch_graph(df, "lot_id", ["tool", "chamber"], "failed")
    shared = shared_history(graph, ["L1", "L2"])
    assert "tool:ETCH-07" in shared
    assert "chamber:CH-B" in shared

    people = pd.DataFrame({"group_id": ["G1", "G1", "G2"], "late": [True, False, False]})
    peer = peer_failure_rate(people, "group_id", "late")
    assert peer.iloc[0] == 0.0
    assert peer.iloc[1] == 1.0


def test_tree_hotspots_rank_high_fail_nodes():
    df = pd.DataFrame(
        {
            "tool": ["ETCH-07"] * 12 + ["ETCH-01"] * 12,
            "failed": [True] * 10 + [False] * 2 + [False] * 12,
        }
    )
    tree = build_tree(df, ["tool"], "failed")
    hot = hotspots(tree, min_n=10, top=1)
    assert "ETCH-07" in hot.iloc[0]["path"]


def test_commonality_ranks_planted_chamber():
    genealogy = generate_genealogy(n_lots=180, seed=11)
    ranking = commonality(
        genealogy,
        entity_col="lot_id",
        label_col="failed",
        candidate_cols=["tool_chamber", "tool", "chamber"],
        min_support=5,
    )
    top = ranking.head(5)
    assert ((top["attribute"] == "tool_chamber") & (top["value"] == "ETCH-07/CH-B")).any()


def test_commonality_ranks_planted_officer():
    portfolio = generate_portfolio(n_borrowers=360, seed=17)
    ranking = commonality(
        portfolio,
        entity_col="borrower_id",
        label_col="late",
        candidate_cols=["branch", "officer", "group_id"],
        min_support=5,
    )
    top_officers = ranking[ranking["attribute"] == "officer"].head(3)
    assert "OFF-14" in set(top_officers["value"])


def test_wafer_model_beats_chance():
    result = train_wafer_model(n_per_class=30, seed=3)
    assert result["accuracy"] > 0.6
