"""Synthetic fab shift logs.

Real engineer notes are confidential, so every record here is synthetic.
A hidden ground truth is planted in the genealogy table: lots that touched
ETCH-07 chamber B fail far more often than lots that did not.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

STEPS = ["lithography", "etch", "deposition", "cmp", "implant", "inspect"]
STEP_PHRASE = {
    "lithography": ["lithography", "litho", "photo"],
    "etch": ["etch", "etching"],
    "deposition": ["deposition", "cvd", "deposit"],
    "cmp": ["cmp", "polish"],
    "implant": ["implant", "implantation"],
    "inspect": ["inspect", "inspection"],
}
TOOLS = {
    "lithography": ["LITHO-01", "LITHO-02", "LITHO-03", "LITHO-04"],
    "etch": ["ETCH-01", "ETCH-02", "ETCH-03", "ETCH-04", "ETCH-05", "ETCH-06", "ETCH-07", "ETCH-08"],
    "deposition": ["DEP-01", "DEP-02", "CVD-01", "CVD-02"],
    "cmp": ["CMP-01", "CMP-02", "CMP-03"],
    "implant": ["IMP-01", "IMP-02", "IMP-03", "IMP-04"],
    "inspect": ["DEP-03", "LITHO-01"],
}
CHAMBERS = ["A", "B", "C", "D"]
DEFECTS = {
    "scratch": ["scratch", "scratched", "scribe mark"],
    "particle": ["particle", "particles", "contamination"],
    "edge-ring": ["edge-ring", "edge ring", "ring at the edge"],
    "center": ["center", "centre", "center spot"],
    "donut": ["donut", "doughnut", "donut pattern"],
    "residue": ["residue", "resist leftover", "leftover resist"],
    "edge-loc": ["edge-loc", "edge loc"],
    "random": ["random", "scattered", "random defects"],
}
ACTIONS = {
    "hold": ["hold", "hold lot", "on hold"],
    "rework": ["rework", "re-work", "strip and redo"],
    "scrap": ["scrap", "scrapped"],
    "monitor": ["monitor", "watch", "keep watching"],
    "release": ["release", "released", "ship"],
    "clean": ["clean", "clean chamber", "chamber clean"],
}

PLANTED_TOOL = "ETCH-07"
PLANTED_CHAMBER = "CH-B"


def _lot_code(rng: random.Random) -> str:
    return f"{rng.choice('ABCDEFGH')}{rng.randint(1, 9)}{rng.choice('ABCDEFGH')}{rng.randint(10, 99)}"


def _formal_note(rng: random.Random, rec: dict) -> str:
    parts = [f"Lot {rec['lot_id']}"]
    if rec["wafer_id"]:
        parts.append(rec["wafer_id"])
    if rec["step"]:
        parts.append(f"step {rec['step']}")
    if rec["tool"]:
        parts.append(f"tool {rec['tool']}")
    if rec["chamber"]:
        parts.append(rec["chamber"])
    if rec["defect_type"]:
        parts.append(f"defect {rec['defect_type']}")
    if rec["action"]:
        parts.append(f"action {rec['action']}")
    return ". ".join(parts) + "."


def _informal_note(rng: random.Random, rec: dict, gold: dict) -> str:
    lot = gold["lot_id"].split("-", 1)[1]
    bits = [f"lot {lot}"]
    if gold["wafer_id"]:
        bits.append(f"wafer {int(gold['wafer_id'].split('-')[1])}")
    if gold["step"]:
        bits.append(rng.choice(STEP_PHRASE[gold["step"]]))
    if gold["tool"]:
        family, num = gold["tool"].split("-")
        bits.append(f"{family.lower()} tool {int(num)}")
    if gold["chamber"]:
        letter = gold["chamber"].split("-")[1]
        bits.append(rng.choice([f"chamber {letter}", f"ch. {letter}"]))
    if gold["defect_type"]:
        bits.append(rng.choice(DEFECTS[gold["defect_type"]]))
    if gold["action"]:
        bits.append(rng.choice(ACTIONS[gold["action"]]))
    rng.shuffle(bits[1:]) if len(bits) > 2 else None
    return "Shift note: " + ", ".join(bits) + "."


def generate_logs(n: int = 120, seed: int = 7) -> list[dict]:
    """Return labeled synthetic notes. Gold values are canonical."""
    rng = random.Random(seed)
    records = []
    defect_keys = list(DEFECTS)
    action_keys = list(ACTIONS)
    for i in range(n):
        step = rng.choice(STEPS)
        tool = rng.choice(TOOLS[step])
        chamber = f"CH-{rng.choice(CHAMBERS)}"
        gold = {
            "lot_id": f"LOT-{_lot_code(rng)}",
            "wafer_id": None if rng.random() < 0.12 else f"WFR-{rng.randint(1, 25):02d}",
            "step": step,
            "tool": tool,
            "chamber": None if rng.random() < 0.08 else chamber,
            "defect_type": None if rng.random() < 0.1 else rng.choice(defect_keys),
            "action": None if rng.random() < 0.1 else rng.choice(action_keys),
        }
        informal = rng.random() < 0.5
        if informal:
            text = _informal_note(rng, gold, gold)
        else:
            # Formal text uses the canonical labels, which regex is built for.
            shown = dict(gold)
            if shown["step"]:
                shown["step"] = shown["step"]
            if shown["defect_type"]:
                shown["defect_type"] = shown["defect_type"]
            if shown["action"]:
                shown["action"] = shown["action"]
            text = _formal_note(rng, shown)
            text = text.replace("Lot LOT-", "LOT-").replace("Lot ", "")
            if shown["lot_id"]:
                text = f"{shown['lot_id']} " + text.split(" ", 1)[-1] if text.startswith("LOT-") else text
        records.append(
            {
                "id": f"fab-{i:04d}",
                "synthetic": True,
                "style": "informal" if informal else "formal",
                "text": text,
                "gold": gold,
            }
        )
    return records


def generate_genealogy(n_lots: int = 240, seed: int = 11):
    """One row per lot-step touch. Planted fault: ETCH-07 / CH-B."""
    import pandas as pd

    rng = random.Random(seed)
    rows = []
    for i in range(n_lots):
        lot_id = f"LOT-{_lot_code(rng)}"
        touched_fault = False
        visits = []
        for step in STEPS:
            tool = rng.choice(TOOLS[step])
            chamber = f"CH-{rng.choice(CHAMBERS)}"
            if step == "etch" and rng.random() < 0.18:
                tool = PLANTED_TOOL
                chamber = PLANTED_CHAMBER if rng.random() < 0.55 else f"CH-{rng.choice(CHAMBERS)}"
            visits.append((step, tool, chamber))
            if tool == PLANTED_TOOL and chamber == PLANTED_CHAMBER:
                touched_fault = True
        failed = touched_fault if rng.random() > 0.08 else (not touched_fault and rng.random() < 0.06)
        if not touched_fault:
            failed = rng.random() < 0.07
        elif touched_fault:
            failed = rng.random() < 0.82
        for step, tool, chamber in visits:
            rows.append(
                {
                    "lot_id": lot_id,
                    "step": step,
                    "tool": tool,
                    "chamber": chamber,
                    "tool_chamber": f"{tool}/{chamber}",
                    "failed": bool(failed),
                    "synthetic": True,
                }
            )
    return pd.DataFrame(rows)


def write_gold(path: str | Path | None = None, n: int = 120, seed: int = 7) -> Path:
    path = Path(path) if path else Path(__file__).parent / "labels" / "gold.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    records = generate_logs(n=n, seed=seed)
    path.write_text("".join(json.dumps(r) + "\n" for r in records))
    return path


if __name__ == "__main__":
    print(write_gold())
