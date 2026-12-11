"""Graphs: lot -> tool/chamber genealogy (fab), borrower -> group/officer/branch (microfinance)."""
from __future__ import annotations

import networkx as nx
import pandas as pd


def build_touch_graph(df: pd.DataFrame, entity_col: str, attr_cols: list[str], label_col: str | None = None) -> nx.Graph:
    """Bipartite graph: each entity (lot, borrower) links to everything it touched.

    Attribute nodes are named "col:value", e.g. "tool_chamber:ETCH-07/B".
    """
    G = nx.Graph()
    for row in df.to_dict("records"):
        entity = row[entity_col]
        if entity not in G:
            G.add_node(entity, kind="entity", failed=False)
        if label_col:
            G.nodes[entity]["failed"] = G.nodes[entity]["failed"] or bool(row[label_col])
        for col in attr_cols:
            node = f"{col}:{row[col]}"
            G.add_node(node, kind=col)
            G.add_edge(entity, node)
    return G


def entities_touching(G: nx.Graph, node: str) -> list[str]:
    return [n for n in G.neighbors(node) if G.nodes[n].get("kind") == "entity"]


def node_fail_rate(G: nx.Graph, node: str) -> float:
    ents = entities_touching(G, node)
    return sum(G.nodes[e]["failed"] for e in ents) / len(ents) if ents else float("nan")


def shared_history(G: nx.Graph, entities: list[str]) -> set[str]:
    """What do these failing lots (or late borrowers) ALL have in common?"""
    sets = [set(G.neighbors(e)) for e in entities]
    return set.intersection(*sets) if sets else set()


def peer_failure_rate(df: pd.DataFrame, group_col: str, label_col: str) -> pd.Series:
    """Joint-liability signal: failure rate of the OTHER members of each row's group."""
    grouped = df.groupby(group_col)[label_col]
    total = grouped.transform("sum").astype(float)
    size = grouped.transform("size").astype(float)
    own = df[label_col].astype(float)
    return ((total - own) / (size - 1)).where(size > 1)