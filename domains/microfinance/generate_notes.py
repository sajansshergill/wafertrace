"""Synthetic loan-officer field notes.

Real visit notes are confidential, so every record here is synthetic.
The genealogy table plants a struggling branch, BR-KSM, whose borrowers
go late far more often than the rest of the portfolio.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

BRANCHES = ["BR-NBO", "BR-MSA", "BR-KSM", "BR-KIS", "BR-ELD", "BR-NKR"]
OFFICERS = {
    "BR-NBO": ["OFF-01", "OFF-02", "OFF-03"],
    "BR-MSA": ["OFF-04", "OFF-05"],
    "BR-KSM": ["OFF-06", "OFF-07", "OFF-14"],
    "BR-KIS": ["OFF-08", "OFF-09"],
    "BR-ELD": ["OFF-10", "OFF-11"],
    "BR-NKR": ["OFF-12", "OFF-13"],
}
PURPOSES = {
    "agriculture": ["agriculture", "farm", "farming", "crops"],
    "retail": ["retail", "shop", "kiosk", "trading"],
    "education": ["education", "school fees", "tuition"],
    "housing": ["housing", "home repair"],
    "livestock": ["livestock", "cattle", "goats", "poultry"],
}
ISSUES = {
    "late-payment": ["late-payment", "late payment", "paid late", "days late"],
    "missed-installment": ["missed-installment", "missed installment", "skipped payment"],
    "group-default": ["group-default", "group default", "group arrears"],
    "partial-payment": ["partial-payment", "partial payment", "paid part"],
    "current": ["current", "on time", "paid in full"],
}
REASONS = {
    "cash-flow": ["cash-flow", "cash flow", "short on cash"],
    "illness": ["illness", "sick", "hospital"],
    "market-shock": ["market-shock", "market shock", "poor sales"],
    "crop-failure": ["crop-failure", "crop failure", "drought"],
    "family-emergency": ["family-emergency", "family emergency", "funeral"],
}

PLANTED_BRANCH = "BR-KSM"
PLANTED_OFFICER = "OFF-14"


def _formal_note(gold: dict) -> str:
    parts = [gold["borrower_id"]]
    if gold["group_id"]:
        parts.append(gold["group_id"])
    if gold["branch"]:
        parts.append(gold["branch"])
    if gold["officer"]:
        parts.append(gold["officer"])
    if gold["purpose"]:
        parts.append(f"purpose {gold['purpose']}")
    if gold["issue"]:
        parts.append(f"issue {gold['issue']}")
    if gold["reason"]:
        parts.append(f"reason {gold['reason']}")
    return "Visit: " + " ".join(parts) + "."


def _informal_note(rng: random.Random, gold: dict) -> str:
    bits = [f"borrower {int(gold['borrower_id'].split('-')[1])}"]
    if gold["group_id"]:
        bits.append(f"group {int(gold['group_id'].split('-')[1])}")
    if gold["branch"]:
        bits.append(f"branch {gold['branch'].split('-')[1]}")
    if gold["officer"]:
        bits.append(f"officer {int(gold['officer'].split('-')[1])}")
    if gold["purpose"]:
        bits.append(rng.choice(PURPOSES[gold["purpose"]]))
    if gold["issue"]:
        bits.append(rng.choice(ISSUES[gold["issue"]][1:]))
    if gold["reason"]:
        bits.append(rng.choice(REASONS[gold["reason"]][1:]))
    return "Field note: " + ", ".join(bits) + "."


def generate_notes(n: int = 120, seed: int = 13) -> list[dict]:
    rng = random.Random(seed)
    records = []
    purpose_keys = list(PURPOSES)
    issue_keys = list(ISSUES)
    reason_keys = list(REASONS)
    for i in range(n):
        branch = rng.choice(BRANCHES)
        officer = rng.choice(OFFICERS[branch])
        issue = None if rng.random() < 0.08 else rng.choice(issue_keys)
        reason = None
        if issue and issue != "current" and rng.random() > 0.15:
            reason = rng.choice(reason_keys)
        gold = {
            "borrower_id": f"BOR-{rng.randint(1000, 1899):04d}",
            "group_id": None if rng.random() < 0.1 else f"GRP-{rng.randint(1, 24):02d}",
            "branch": branch,
            "officer": None if rng.random() < 0.06 else officer,
            "purpose": None if rng.random() < 0.08 else rng.choice(purpose_keys),
            "issue": issue,
            "reason": reason,
        }
        informal = rng.random() < 0.5
        text = _informal_note(rng, gold) if informal else _formal_note(gold)
        records.append(
            {
                "id": f"mfi-{i:04d}",
                "synthetic": True,
                "style": "informal" if informal else "formal",
                "text": text,
                "gold": gold,
            }
        )
    return records


def generate_portfolio(n_borrowers: int = 360, seed: int = 17):
    """One row per borrower. Planted fault: branch BR-KSM, strongest at OFF-14."""
    import pandas as pd

    rng = random.Random(seed)
    rows = []
    for i in range(n_borrowers):
        branch = BRANCHES[i % len(BRANCHES)]
        officer = rng.choice(OFFICERS[branch])
        group = f"GRP-{rng.randint(1, 24):02d}"
        purpose = rng.choice(list(PURPOSES))
        if branch == PLANTED_BRANCH and officer == PLANTED_OFFICER:
            late = rng.random() < 0.78
        elif branch == PLANTED_BRANCH:
            late = rng.random() < 0.46
        else:
            late = rng.random() < 0.11
        months = []
        for m in range(1, 7):
            if late and m >= 3:
                days = rng.randint(8, 40)
            elif late:
                days = rng.randint(0, 12)
            else:
                days = rng.randint(0, 3)
            months.append(days)
        rows.append(
            {
                "borrower_id": f"BOR-{1000 + i:04d}",
                "group_id": group,
                "branch": branch,
                "officer": officer,
                "purpose": purpose,
                "late": bool(late),
                "days_late": months,
                "synthetic": True,
            }
        )
    return pd.DataFrame(rows)


def repayment_long(portfolio) -> "object":
    import pandas as pd

    rows = []
    for rec in portfolio.to_dict("records"):
        for month, days in enumerate(rec["days_late"], start=1):
            rows.append(
                {
                    "borrower_id": rec["borrower_id"],
                    "month": month,
                    "days_late": days,
                    "branch": rec["branch"],
                    "officer": rec["officer"],
                    "group_id": rec["group_id"],
                    "late": rec["late"],
                }
            )
    return pd.DataFrame(rows)


def write_gold(path: str | Path | None = None, n: int = 120, seed: int = 13) -> Path:
    path = Path(path) if path else Path(__file__).parent / "labels" / "gold.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    records = generate_notes(n=n, seed=seed)
    path.write_text("".join(json.dumps(r) + "\n" for r in records))
    return path


if __name__ == "__main__":
    print(write_gold())
