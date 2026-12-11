from wafertrace_core.api.arxiv import parse_feed
from wafertrace_core.api.edgar import filings_frame, latest_filings
from wafertrace_core.api.worldbank import parse_json, parse_xml
from wafertrace_core.fixtures import ARXIV_XML, EDGAR_JSON, WORLDBANK_JSON, WORLDBANK_XML


def test_arxiv_feed_flattens_entries():
    rows, total = parse_feed(ARXIV_XML)
    assert total == 2
    assert rows[0]["arxiv_id"] == "2401.00001v1"
    assert "Wafer map" in rows[0]["title"]
    assert rows[0]["authors"] == ["A. Chen", "R. Patel"]
    assert rows[0]["primary_category"] == "cs.CV"


def test_edgar_filings_frame_builds_document_urls():
    df = filings_frame(EDGAR_JSON)
    assert list(df["form"]) == ["20-F", "6-K", "4"]
    assert df.loc[0, "url"].startswith("https://www.sec.gov/Archives/edgar/data/1046179/")
    assert "000104617924000001" in df.loc[0, "url"]


def test_worldbank_json_and_xml_agree():
    json_rows, pages = parse_json(WORLDBANK_JSON)
    xml_rows, xml_pages = parse_xml(WORLDBANK_XML)
    assert pages == xml_pages == 1
    assert [r["iso3"] for r in json_rows] == [r["iso3"] for r in xml_rows]
    assert [r["value"] for r in json_rows] == [r["value"] for r in xml_rows]
    assert json_rows[0]["year"] == 2021


def test_latest_filings_filters_forms(monkeypatch):
    monkeypatch.setattr("wafertrace_core.api.edgar.get_submissions", lambda cik, user_agent: EDGAR_JSON)
    df = latest_filings(forms=("6-K", "20-F"))
    assert set(df["form"]) == {"20-F", "6-K"}
    assert df.iloc[0]["form"] == "20-F"
