from wafertrace_core.pipeline import run_pipeline
from wafertrace_core.report import render


def test_pipeline_finds_planted_causes():
    result = run_pipeline(write=False)
    assert result["root_cause"]["fab"]["hit"]["found"]
    assert result["root_cause"]["fab"]["hit"]["rank"] <= 3
    assert result["root_cause"]["microfinance"]["hit"]["found"]
    assert result["root_cause"]["microfinance"]["hit"]["rank"] <= 3
    assert result["models"]["wafer"]["accuracy"] > 0.6
    html = render(result)
    assert "WaferTrace" in html
    assert "ETCH-07/CH-B" in html
