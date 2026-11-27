# Generative Claims Intelligence

A simple base project for AI-assisted insurance claims triage.

**Pipeline:** claim input → explainable rule-based risk score → LLM analysis
(summary, entities, red flags, recommendation, customer letter) → report.

## Run
```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your_key   # optional; works offline without it
python claims_engine.py             # CLI on sample claims
streamlit run app.py                # web UI
```

## Ideas to extend
- PDF/image ingestion (OCR) for claim documents
- RAG over policy wording to check coverage
- Database + audit log, human-in-the-loop approval
- Fraud-ring detection with graph analysis; ML risk model alongside rules
