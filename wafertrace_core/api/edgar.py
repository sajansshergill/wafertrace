"""SEC EDGAR submissions API: JSON stored column-wise (a dict of parallel lists)."""
from __future__ import annotations

import os

import pandas as pd

from .base import ApiClient

TSMC_CIK = "0001046179"


def get_submissions(cik: str = TSMC_CIK, user_agent: str | None = None) -> dict:
    user_agent = user_agent or os.environ.get("SEC_USER_AGENT")
    if not user_agent:
        raise ValueError("SEC requires a User-Agent like 'Your Name you@example.com' (set SEC_USER_AGENT)")
    client = ApiClient("https://data.sec.gov", headers={"User-Agent": user_agent}, min_interval=0.15)
    return client.get(f"submissions/CIK{cik.zfill(10)}.json").json()


def filings_frame(submissions: dict) -> pd.DataFrame:
    """Column-oriented 'recent filings' JSON -> one row per filing, with a link to the document."""
    df = pd.DataFrame(submissions["filings"]["recent"])
    if df.empty:
        return df
    cik = int(submissions["cik"])
    df["company"] = submissions.get("name")
    df["filingDate"] = pd.to_datetime(df["filingDate"])
    df["url"] = [
        f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{doc}"
        for acc, doc in zip(df["accessionNumber"], df["primaryDocument"])
    ]
    return df


def latest_filings(forms=("6-K", "20-F"), cik: str = TSMC_CIK, user_agent: str | None = None) -> pd.DataFrame:
    df = filings_frame(get_submissions(cik, user_agent))
    return df[df["form"].isin(forms)].sort_values("filingDate", ascending=False)