# Qamh Foods — Stateful Multi-Supplier Research Agent

A LangGraph + ChromaDB + Gemini stateful research agent that evaluates competing raw-material suppliers for Qamh Foods, enforces conflict resolution and certificate expiry rules as of `2026-11-15`, persists thread memory in SQLite, and produces citation-backed comparison reports.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add your Gemini API key (GEMINI_API_KEY) to .env
```

This project uses the **Gemini API free tier** (`gemini-3.5-flash-lite`), keeping each full research run to `6` model calls (`<= 15` limit) and thread follow-up queries to `1` model call, with automatic retry on transient `429` / `503` errors. Embeddings use Chroma's built-in local `all-MiniLM-L6-v2` ONNX embedding function (zero API calls).

## 1. Ingest Supplier Documents

Loads all `25` markdown files from `data/supplier_docs/`, splits by markdown headings first and then `chunk_size=600, chunk_overlap=100`, attaches all 6 metadata fields (`source_file`, `supplier`, `vendor_id`, `material`, `document_type`, `document_date`), and persists idempotently via deterministic SHA-256 chunk IDs:

```bash
PYTHONPATH=src python -m research_agent.ingest
```

Running `ingest.py` twice yields `99` chunks with zero duplicates (`Ingested 25 files -> 99 chunks (collection count: 99)`).

## 2. Sample Retrieval Output (`retrieve("current price of 72% flour", material="wheat_flour", k=4)`)

```text
[1] sinai-crest_price-list_2026-10.md (2026-10-01, dist=0.8677)
[Source: sinai-crest_price-list_2026-10.md | Supplier: Sinai Crest Flour Co. (V-1004) | Material: wheat_flour | Type: price_list | Date: 2026-10-01] ## Conditions - Valid from 1 October 2026 to 31 December 2026.

[2] sinai-crest_price-list_2026-10.md (2026-10-01, dist=0.926)
[Source: sinai-crest_price-list_2026-10.md | Supplier: Sinai Crest Flour Co. (V-1004) | Material: wheat_flour | Type: price_list | Date: 2026-10-01] ## Prices (EGP per tonne, delivered, 25 kg bags) | Product | Price |

[3] sinai-crest_audit-note_2026-10.md (2026-10-12, dist=0.9882)
[Source: sinai-crest_audit-note_2026-10.md | Supplier: Sinai Crest Flour Co. (V-1004) | Material: wheat_flour | Type: audit_note | Date: 2026-10-12] ## Quality on arrival - Average moisture 13.9%. One lot arrived at 14.4

[4] golden-spike_price-list_2026-10.md (2026-10-01, dist=0.9883)
[Source: golden-spike_price-list_2026-10.md | Supplier: Golden Spike Mills (V-1001) | Material: wheat_flour | Type: price_list | Date: 2026-10-01] ## Prices (EGP per tonne, delivered to customer site in Greater Cairo, Sharqia and Qalyubia)
```

## 3. Retrieval Evaluation

```bash
PYTHONPATH=src python eval/run_retrieval_eval.py
```

- **Baseline (`k = 2`):** `10 / 10` hits, mean recall **`0.900`**
- **Final (`k = 4`):** **`10 / 10` hits**, mean recall **`0.950`** (target `>= 8 / 10`)
- Full per-question breakdown and analysis: [`eval/retrieval_eval.md`](eval/retrieval_eval.md) and [`eval/retrieval_results.csv`](eval/retrieval_results.csv).

## 4. Run the Research Agent

```bash
# Wheat flour evaluation (writes reports/wheat_flour_report.md)
PYTHONPATH=src python -m research_agent --material wheat_flour --thread flour-jan27

# Follow-up in same thread (1 model call, uses saved findings)
PYTHONPATH=src python -m research_agent --material wheat_flour --thread flour-jan27 \
  --question "Which shortlisted supplier has the longest payment terms?"

# Isolated BOPP film thread (zero cross-thread leakage)
PYTHONPATH=src python -m research_agent --material bopp_film --thread bopp-jan27
```

- Graph diagram & node notes: [`docs/graph.md`](docs/graph.md)
- Comparison report: [`reports/wheat_flour_report.md`](reports/wheat_flour_report.md)
- Multi-thread console output: [`reports/thread_demo.md`](reports/thread_demo.md)

## Known Limits & AI Assistant Usage
- **Known limits:** When evaluating `k = 4` across multi-document conflict questions, retrieval relies on vector similarity plus material metadata filters without a secondary cross-encoder re-ranker; additionally, running the full graph assumes valid Gemini API access via `.env`.
- **AI assistant usage:** AI coding assistance was used to draft initial boilerplate for the LangGraph state reducers, retrieval evaluation harness, and unit tests; all outputs, citations, certificate dates, and procurement conflicts were verified directly against `data/supplier_docs/`.
