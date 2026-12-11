# WaferTrace

**One extraction-and-structuring engine, two industries: semiconductor yield and microfinance risk.**

WaferTrace takes messy inputs (free-text engineer notes, JSON/XML APIs, wafer maps, sensor runs, loan records) and turns them into clean data structures (grids, graphs, trees, sequences). Those structures feed ML models and a root-cause analysis that answers one question:

> *Something went wrong. Where is it coming from?*

- **Fab pack:** a yield excursion hits. Which tool or chamber keeps showing up across the failing lots?
- **Microfinance pack:** delinquency spikes. Which branch, loan officer or lending group keeps showing up across the late loans?

Both packs answer the question with the same method (commonality analysis), the same extraction harness and the same evaluation.

---

## Why this project exists

I built this to learn how data engineering works in two very different industries, and to show that the core skills carry over:

- Extracting structured information from unstructured text with **regex, named-entity recognition and LLMs**, and **measuring** which one works best instead of assuming
- Pulling **semi-structured JSON and XML** from REST APIs into usable pipelines
- Modeling data as the shape the problem needs: **grids, graphs, trees, sequences**
- Feeding the result into **ML and deep learning** models and downstream analytics

My background is QA/SDET, so every extraction step here comes with a labeled test set and a scorecard. If a pipeline can't tell you how often it's wrong, you shouldn't trust it.

---

## Architecture

```mermaid
flowchart LR
    subgraph Sources
        A1[arXiv API<br/>XML]
        A2[SEC EDGAR API<br/>JSON]
        A3[World Bank API<br/>JSON / XML]
        B1[WM-811K<br/>wafer maps]
        B2[SECOM<br/>sensor data]
        B3[Kiva loans<br/>text + tabular]
        C1[Engineer shift logs<br/>synthetic]
        C2[Loan officer notes<br/>synthetic]
    end

    subgraph Core["wafertrace-core"]
        D1[API clients<br/>retry · paginate · flatten]
        D2[Extraction<br/>regex · spaCy NER · LLM]
        D3[Eval harness<br/>precision · recall · F1]
        D4[Structure builders<br/>grid · graph · tree · sequence]
    end

    subgraph Outputs
        E1[Wafer pattern CNN]
        E2[Delinquency model]
        E3[Commonality<br/>root-cause ranking]
        E4[Reports + notebooks]
    end

    A1 & A2 & A3 --> D1
    C1 & C2 & B3 --> D2
    D2 --> D3
    D1 & D2 & B1 & B2 --> D4
    D4 --> E1 & E2 & E3
    E1 & E2 & E3 --> E4
```

---

## Repository layout

```
wafertrace/
├── README.md
├── pyproject.toml
├── .env.example                 # API keys (LLM provider, SEC user-agent)
├── wafertrace_core/
│   ├── api/                     # REST clients: arxiv.py, edgar.py, worldbank.py
│   ├── extract/                 # regex_extractor.py, ner_extractor.py, llm_extractor.py
│   ├── eval/                    # scorecard.py: precision/recall/F1 per field, error buckets
│   ├── structures/              # grid.py, graph.py, tree.py, sequence.py
│   └── rootcause/               # commonality.py: domain-agnostic suspect ranking
├── domains/
│   ├── fab/
│   │   ├── schema.json          # lot_id, wafer_id, step, tool, chamber, defect_type, action
│   │   ├── generate_logs.py     # synthetic engineer shift notes
│   │   └── labels/              # hand-labeled gold set
│   └── microfinance/
│       ├── schema.json          # borrower_id, group_id, branch, officer, purpose, issue, reason
│       ├── generate_notes.py    # synthetic loan officer field notes
│       └── labels/              # hand-labeled gold set
├── notebooks/
│   ├── 01_api_ingest.ipynb
│   ├── 02_synthetic_text.ipynb
│   ├── 03_extraction_eval.ipynb
│   ├── 04_structures.ipynb
│   ├── 05_models.ipynb
│   ├── 06_root_cause.ipynb
│   └── 07_microfinance_pack.ipynb
├── tests/
└── docs/
    ├── industry_primer_fab.md
    └── industry_primer_microfinance.md
```

---

## Data sources

| Source | Type | Domain | What it's used for |
|---|---|---|---|
| [WM-811K](https://www.kaggle.com/datasets/qingyi/wm811k-wafer-map) | Wafer maps (grids) | Fab | Defect pattern classification (Center, Donut, Edge-Ring, Scratch, Random, …) |
| [SECOM](https://archive.ics.uci.edu/dataset/179/secom) | Sensor readings + pass/fail | Fab | Process sensor features, sequence modeling |
| [arXiv API](https://info.arxiv.org/help/api/index.html) | XML (Atom) | Fab | Research on wafer defects and yield, parsed into a literature table |
| [SEC EDGAR](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) | JSON | Fab | TSMC filings metadata (industry context) |
| [Kiva loans](https://www.kaggle.com/datasets/kiva/data-science-for-good-kiva-crowdfunding) | Tabular + free text | Microfinance | Real loan purposes and descriptions for extraction |
| [World Bank API](https://datahelpdesk.worldbank.org/knowledgebase/topics/125589) | JSON or XML | Microfinance | Country-level financial inclusion and credit indicators |
| Synthetic shift logs | Free text | Fab | Unstructured excursion notes (no real fab text is public) |
| Synthetic field notes | Free text | Microfinance | Loan officer visit notes, repayment issues |

> **About synthetic data:** real fab engineering logs and loan officer notes are confidential, so they aren't publicly available. The synthetic text is generated with an LLM from controlled templates, and a hidden "ground truth" is planted in it (e.g. one faulty chamber, one struggling branch). That lets the root-cause step be checked against a known answer. Every synthetic file is labeled as synthetic.

---

## Pipeline stages

### 1. API ingestion
REST clients that handle pagination, rate limits, retries with backoff and the required headers (SEC asks for a descriptive `User-Agent`). XML is parsed with `lxml` and JSON is normalized with `pandas.json_normalize`. Everything lands as tidy Parquet tables.

### 2. Extraction: three methods, one scorecard
Every text record goes through three extractors:

| Method | Strength | Weakness |
|---|---|---|
| **Regex** | Fast, exact on IDs (`LOT-A3F21`, `ETCH-07B`) | Breaks on free-form phrasing |
| **spaCy NER** (custom labels) | Handles variation and runs locally | Needs training examples |
| **LLM structured output** (JSON schema) | Handles messy language, extracts reasons and intent | Cost, latency, can hallucinate IDs |

Each method is scored against a labeled gold set (120 synthetic records per domain). The live LLM path is implemented; the published scorecard uses the offline structured extractor when no API key is set, so the numbers stay reproducible.

| Field | Regex F1 | NER F1 | Offline structured F1 | Hybrid F1 |
|---|---|---|---|---|
| fab tool | 0.652 | 0.681 | 1.000 | 1.000 |
| fab defect type | 1.000 | 1.000 | 1.000 | 1.000 |
| fab action | 1.000 | 1.000 | 1.000 | 1.000 |
| microfinance branch | 0.621 | 1.000 | 1.000 | 1.000 |
| microfinance issue | 1.000 | 1.000 | 1.000 | 1.000 |
| microfinance reason | 1.000 | 1.000 | 1.000 | 1.000 |

Errors are grouped by type (missed entity, wrong boundary, invented value) so the failure modes are visible, not just the averages. A **hybrid** extractor (regex for IDs, LLM for meaning, with a validation check that every ID the LLM returns actually appears in the source text) is the target design.

### 3. Structure builders

| Structure | Fab | Microfinance |
|---|---|---|
| **Grid** | Wafer map (die pass/fail by x, y) | Borrower × month repayment heatmap |
| **Sequence** | Sensor readings across a process run | Payment history per loan |
| **Graph** | Lot → step → tool → chamber genealogy (NetworkX) | Joint-liability lending groups, borrower ↔ officer ↔ branch |
| **Tree** | Defect taxonomy | Region → branch → officer → borrower |

### 4. Models
- **Fab:** a small CNN that classifies wafer-map defect patterns, plus feature selection and a classifier on SECOM pass/fail.
- **Microfinance:** an early-delinquency model combining repayment sequence features with fields extracted from notes.
- **LLM optimization (stretch):** zero-shot vs. few-shot vs. a small fine-tuned model on extraction F1, cost per 1,000 records and latency.

### 5. Root cause: commonality analysis
For each candidate entity (tool, chamber, branch, officer), compare how often it appears in failing records vs. passing ones, and rank by lift with a significance test. The same `rootcause/commonality.py` runs in both domains; only the graph it walks is different.

Success check: does the planted faulty chamber or struggling branch come out at the top of the ranking?

---

## Getting started

```bash
git clone https://github.com/sajansshergill/wafertrace.git
cd wafertrace
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env        # add your LLM API key and SEC user-agent string
python -m wafertrace_core run
python -m wafertrace_core serve
```

The pipeline runs on synthetic wafer maps, sensor runs, and notes, plus fixture payloads for the public APIs. Optional Kaggle downloads can go in `data/raw/`. Notebooks are in `notebooks/`.

Run tests:
```bash
pytest -q
```

---

## Results

From `python -m wafertrace_core run` on the synthetic packs:

- Fab regex overall F1 is 0.824, NER is 0.885, hybrid is 1.000. Regex is perfect on formal notes and weaker on informal IDs.
- Planted fab cause `ETCH-07/CH-B` ranks first, lift 4.65.
- Planted microfinance branch `BR-KSM` ranks first. Officer `OFF-14` ranks second, behind that branch.
- Wafer-pattern accuracy is 0.944. Sensor pass/fail accuracy is 0.880. Early-delinquency accuracy is 1.000 on this synthetic portfolio.
- The static demo is written to `site/index.html` and `docs/index.html`.
- Published demo: https://sajansshergill.github.io/wafertrace/

Notebooks cover the same stages: `03_extraction_eval.ipynb`, `05_models.ipynb`, `06_root_cause.ipynb`, and `07_microfinance_pack.ipynb`.

---

## What I learned about each industry

Short primers live in `docs/`:

- **Semiconductor fabs:** the lot → wafer → die hierarchy, what a yield excursion is, why defect pattern shapes hint at causes (edge-ring patterns and etch/CMP, scratches and handling), and why chamber matching matters.
- **Microfinance:** group lending and joint liability, how repayment schedules work, why loan officer notes carry early warning signals, and how financial inclusion differs by country.

---

## Roadmap

- [x] Fab pack: API ingestion, synthetic logs, extraction eval
- [x] Fab pack: structures, pattern model, commonality ranking
- [x] Microfinance pack: swap schemas and labels, reuse the core
- [x] Hybrid extractor with an ID-validation guardrail
- [ ] LLM fine-tuning comparison
- [x] Short write-up: "Same pipeline, two industries"

---

## Author

**Sajan Shergill**, M.S. Data Science, Pace University
[Portfolio](https://sajansshergill.github.io) · [LinkedIn](https://linkedin.com/in/sajanshergill) · [GitHub](https://github.com/sajansshergill)
