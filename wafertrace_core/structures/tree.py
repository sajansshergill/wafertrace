"""Trees: step -> tool -> chamber (fab), branch -> officer -> group (microfinance)."""
from __future__ import annotations

import pandas as pd


def build_tree(df: pd.DataFrame, levels: list[str], label_col: str, name: str = "all") -> dict:
    def node(frame: pd.DataFrame, depth: int, node_name: str) -> dict:
        n = {"name": str(node_name), "level": levels[depth - 1] if depth else "root",
             "n": len(frame), "fail_rate": float(frame[label_col].mean())}
        if depth < len(levels):
            n["children"] = [node(g, depth + 1, k) for k, g in frame.groupby(levels[depth])]
        return n

    return node(df, 0, name)


def print_tree(tree: dict, indent: int = 0, min_n: int = 0) -> None:
    print(f"{'  ' * indent}{tree['name']}  n={tree['n']}  fail={tree['fail_rate']:.0%}")
    for child in tree.get("children", []):
        if child["n"] >= min_n:
            print_tree(child, indent + 1, min_n)


def hotspots(tree: dict, min_n: int = 10, top: int = 5) -> pd.DataFrame:
    """Flatten the tree and rank nodes with enough volume by fail rate."""
    flat = []

    def walk(n: dict, path: str) -> None:
        here = f"{path}/{n['name']}" if path else n["name"]
        flat.append({"path": here, "level": n["level"], "n": n["n"], "fail_rate": n["fail_rate"]})
        for c in n.get("children", []):
            walk(c, here)

    walk(tree, "")
    df = pd.DataFrame(flat)
    df = df[(df["level"] != "root") & (df["n"] >= min_n)]
    return df.sort_values("fail_rate", ascending=False).head(top).reset_index(drop=True)