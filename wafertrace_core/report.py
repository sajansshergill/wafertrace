"""Write a static report that can be served as the project demo."""
from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _esc(value) -> str:
    return html.escape("" if value is None else str(value))


def _table(rows: list[dict], columns: list[str] | None = None) -> str:
    if not rows:
        return "<p class='muted'>No rows.</p>"
    columns = columns or list(rows[0])
    head = "".join(f"<th>{_esc(c)}</th>" for c in columns)
    body = []
    for row in rows:
        body.append("<tr>" + "".join(f"<td>{_esc(row.get(c))}</td>" for c in columns) + "</tr>")
    return f"<div class='table-wrap'><table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table></div>"


def _f1_table(rows: list[dict]) -> str:
    return _table(rows)


def _style_summary(by_style: dict) -> str:
    parts = []
    for style, scores in by_style.items():
        bits = ", ".join(f"{name} {value}" for name, value in scores.items())
        parts.append(f"{style}: {bits}")
    return "; ".join(parts)


def render(result: dict) -> str:
    fab = result["extraction"]["fab"]
    mfi = result["extraction"]["microfinance"]
    fab_hit = result["root_cause"]["fab"]["hit"]
    mfi_hit = result["root_cause"]["microfinance"]["hit"]
    branch_hit = result["root_cause"]["microfinance"]["branch_hit"]
    models = result["models"]
    payload = json.dumps(
        {
            "fab": fab["examples"],
            "microfinance": mfi["examples"],
        }
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>WaferTrace</title>
  <style>
    :root {{
      --bg: #0f1419;
      --panel: #182028;
      --ink: #e7eef4;
      --muted: #93a4b3;
      --line: #2a3844;
      --accent: #7dcea0;
      --warn: #f0c36a;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "IBM Plex Sans", "Segoe UI", sans-serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.45;
    }}
    header, main, footer {{ max-width: 1100px; margin: 0 auto; padding: 24px; }}
    header {{ padding-top: 40px; }}
    h1 {{ font-size: 2.2rem; margin: 0 0 8px; letter-spacing: -0.03em; }}
    h2 {{ margin-top: 36px; font-size: 1.25rem; }}
    p {{ color: var(--muted); }}
    .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; }}
    .card {{ background: var(--panel); border: 1px solid var(--line); border-radius: 12px; padding: 14px; }}
    .card strong {{ display: block; font-size: 1.4rem; color: var(--accent); }}
    .card span {{ color: var(--muted); font-size: 0.9rem; }}
    .table-wrap {{ overflow-x: auto; margin: 8px 0 16px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.92rem; background: var(--panel); }}
    th, td {{ border-bottom: 1px solid var(--line); text-align: left; padding: 8px; vertical-align: top; white-space: nowrap; }}
    th {{ color: var(--muted); font-weight: 600; }}
    .muted {{ color: var(--muted); }}
    textarea {{ width: 100%; min-height: 90px; background: #10171d; color: var(--ink); border: 1px solid var(--line); border-radius: 8px; padding: 10px; }}
    button {{ background: var(--accent); color: #102016; border: 0; border-radius: 8px; padding: 8px 14px; font-weight: 650; cursor: pointer; }}
    pre {{ background: var(--panel); padding: 12px; overflow: auto; border-radius: 8px; }}
    nav a {{ color: var(--accent); margin-right: 14px; }}
    .ok {{ color: var(--accent); }}
    .note {{ color: var(--warn); }}
  </style>
</head>
<body>
  <header>
    <p class="muted">Extraction, structures, models, and commonality analysis</p>
    <h1>WaferTrace</h1>
    <p>One engine for semiconductor yield excursions and microfinance delinquency. The notes, wafer maps, and sensor runs on this page are synthetic, with a planted cause that the ranking is checked against.</p>
    <nav>
      <a href="#extract">Extraction</a>
      <a href="#cause">Root cause</a>
      <a href="#models">Models</a>
      <a href="#try">Try a note</a>
    </nav>
  </header>
  <main>
    <div class="cards">
      <div class="card"><strong>{_esc(fab_hit.get("rank"))}</strong><span>Rank of planted ETCH-07/CH-B</span></div>
      <div class="card"><strong>{_esc(mfi_hit.get("rank"))}</strong><span>Rank of planted officer OFF-14</span></div>
      <div class="card"><strong>{_esc(branch_hit.get("rank"))}</strong><span>Rank of planted branch BR-KSM</span></div>
      <div class="card"><strong>{_esc(models["wafer"]["accuracy"])}</strong><span>Wafer pattern accuracy</span></div>
      <div class="card"><strong>{_esc(models["delinquency"]["accuracy"])}</strong><span>Early delinquency accuracy</span></div>
      <div class="card"><strong>{_esc(models["secom"]["accuracy"])}</strong><span>Sensor pass/fail accuracy</span></div>
    </div>

    <h2 id="extract">Extraction scorecard</h2>
    <p>F1 by field. Regex expects the written ID form. NER and the offline structured extractor also read informal phrasing. Hybrid keeps a regex ID when the strict pattern hits, and otherwise uses the structured extractor. A live LLM is used only when an API key is configured; this report uses the offline stand-in so the demo stays reproducible.</p>
    <h3>Fab</h3>
    {_f1_table(fab["f1"])}
    <p>Overall F1 by note style: {_esc(_style_summary(fab["f1_by_style"]))}</p>
    <h3>Microfinance</h3>
    {_f1_table(mfi["f1"])}
    <p>Overall F1 by note style: {_esc(_style_summary(mfi["f1_by_style"]))}</p>

    <h2>Ingest sample</h2>
    <p>Parsed from fixture payloads shaped like the arXiv Atom feed, SEC EDGAR submissions JSON, and the World Bank indicators API.</p>
    {_table(result["ingest"]["arxiv"], ["arxiv_id", "title", "primary_category", "published"])}
    <h3>TSMC filings sample</h3>
    {_table(result["ingest"]["edgar"], ["form", "filingDate", "company", "url"])}
    <h3>Account ownership sample</h3>
    {_table(result["ingest"]["worldbank_json"], ["country", "iso3", "indicator", "year", "value"])}

    <h2 id="cause">Root cause</h2>
    <p>Commonality ranks attributes that show up more often among failing lots or late borrowers than the base rate, with a Fisher exact test and Benjamini-Hochberg q-values.</p>
    <h3>Fab ranking</h3>
    <p>Planted cause ETCH-07/CH-B rank: <span class="ok">{_esc(fab_hit.get("rank"))}</span>. Lots: {_esc(result["root_cause"]["fab"]["lots"])}. Fail rate: {_esc(result["root_cause"]["fab"]["fail_rate"])}.</p>
    {_table(result["root_cause"]["fab"]["ranking"], ["attribute", "value", "n_entities", "n_failing", "fail_rate", "base_rate", "lift", "q_value"])}
    <h3>Fab hotspots</h3>
    {_table(result["structures"]["fab_hotspots"])}
    <h3>Microfinance ranking</h3>
    <p>Planted officer OFF-14 rank: <span class="ok">{_esc(mfi_hit.get("rank"))}</span>. Planted branch BR-KSM rank: <span class="ok">{_esc(branch_hit.get("rank"))}</span>. Borrowers: {_esc(result["root_cause"]["microfinance"]["borrowers"])}. Late rate: {_esc(result["root_cause"]["microfinance"]["late_rate"])}.</p>
    {_table(result["root_cause"]["microfinance"]["ranking"], ["attribute", "value", "n_entities", "n_failing", "fail_rate", "base_rate", "lift", "q_value"])}
    <h3>Microfinance hotspots</h3>
    {_table(result["structures"]["microfinance_hotspots"])}

    <h2 id="models">Models</h2>
    {_table([
        {"model": models["wafer"]["name"], "accuracy": models["wafer"]["accuracy"], "test_rows": models["wafer"]["n_test"], "source": models["wafer"]["source"]},
        {"model": models["secom"]["name"], "accuracy": models["secom"]["accuracy"], "test_rows": models["secom"]["n_test"], "source": models["secom"]["source"]},
        {"model": models["delinquency"]["name"], "accuracy": models["delinquency"]["accuracy"], "test_rows": models["delinquency"]["n_test"], "source": models["delinquency"]["source"]},
    ])}
    <p>Edge-ring radial fail profile, center to edge: {_esc(result["structures"]["edge_ring_radial_profile"])}</p>

    <h2 id="try">Try a note</h2>
    <p>This browser demo applies the same formal ID patterns and category phrases used by the regex baseline. Informal notes need the NER or structured extractor in the Python package.</p>
    <label>Domain
      <select id="domain">
        <option value="fab">Fab</option>
        <option value="microfinance">Microfinance</option>
      </select>
    </label>
    <textarea id="note">LOT-A3F21 WFR-07 step etch tool ETCH-07 CH-B defect edge-ring action hold</textarea>
    <p><button id="run" type="button">Extract</button></p>
    <pre id="out">Results appear here.</pre>
  </main>
  <footer>
    <p>WaferTrace · Sajan Shergill · Synthetic demonstration data</p>
  </footer>
  <script>
    const EXAMPLES = {payload};
    const RULES = {{
      fab: {{
        lot_id: /\\bLOT-[A-Z]\\d[A-Z]\\d{{2}}\\b/,
        wafer_id: /\\bWFR-\\d{{1,2}}\\b/,
        tool: /\\b(?:ETCH|LITHO|CMP|CVD|IMP|DEP)-\\d{{2}}\\b/,
        chamber: /\\bCH-[A-D]\\b/,
        step: ["lithography","etch","deposition","cmp","implant","inspect"],
        defect_type: ["scratch","particle","edge-ring","center","donut","residue","edge-loc","random"],
        action: ["hold","rework","scrap","monitor","release","clean"]
      }},
      microfinance: {{
        borrower_id: /\\bBOR-\\d{{4}}\\b/,
        group_id: /\\bGRP-\\d{{2}}\\b/,
        branch: /\\bBR-[A-Z]{{3}}\\b/,
        officer: /\\bOFF-\\d{{2}}\\b/,
        purpose: ["agriculture","retail","education","housing","livestock"],
        issue: ["late-payment","missed-installment","group-default","partial-payment","current"],
        reason: ["cash-flow","illness","market-shock","crop-failure","family-emergency"]
      }}
    }};
    document.getElementById("run").onclick = () => {{
      const domain = document.getElementById("domain").value;
      const text = document.getElementById("note").value;
      const rules = RULES[domain];
      const out = {{}};
      for (const [field, rule] of Object.entries(rules)) {{
        if (rule instanceof RegExp) {{
          const m = text.match(rule);
          out[field] = m ? m[0] : null;
        }} else {{
          out[field] = rule.find(v => text.toLowerCase().includes(v)) || null;
        }}
      }}
      document.getElementById("out").textContent = JSON.stringify(out, null, 2);
    }};
    document.getElementById("domain").onchange = (e) => {{
      const sample = EXAMPLES[e.target.value][0];
      if (sample) document.getElementById("note").value = sample.text;
    }};
  </script>
</body>
</html>
"""


def write_report(result: dict) -> Path:
    site = ROOT / "site"
    site.mkdir(parents=True, exist_ok=True)
    path = site / "index.html"
    path.write_text(render(result))
    (site / "results.json").write_text(json.dumps(result, indent=2, default=str))
    docs = ROOT / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "index.html").write_text(render(result))
    return path
