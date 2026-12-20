# ICMR Clinical Knowledge Graph - Atrial Fibrillation Module

This is the pilot module of a larger clinical Knowledge Graph project, focused on processing the ICMR Atrial Fibrillation Standard Treatment Workflow (STW) document.

## Project Overview

This application extracts clinical information from ICMR treatment guidelines and converts them into a structured Knowledge Graph stored in Neo4j.

## Technology Stack

- Python 3.11+
- PyMuPDF - PDF text extraction
- pdfplumber - Table extraction
- RapidOCR - OCR for images/diagrams
- Pydantic - Data validation
- Neo4j - Knowledge Graph storage
- Google Gemini API (optional) - LLM-assisted extraction

## Project Structure

```
icmr-clinical-kg/
├── data/
│   ├── source/              # Source PDFs
│   ├── extracted/           # Raw extracted JSON
│   └── processed/           # Processed entities, relationships, rules
├── ingestion/               # PDF and OCR extraction
├── extraction/              # Entity and relationship extraction
├── knowledge_graph/         # Neo4j integration
├── scripts/                 # Individual pipeline scripts
├── tests/                   # Unit tests
└── main.py                  # Main execution pipeline
```

## Installation

1. Create a virtual environment:
```bash
python -m venv .venv311
source .venv311/bin/activate  # On Windows: .venv311\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure environment:
```bash
cp .env.example .env
# Edit .env with your Neo4j credentials
```

## Usage

Run the complete pipeline:
```bash
python main.py
```

Run individual phases:
```bash
python scripts/extract_document.py      # Phase 1: PDF extraction
python scripts/extract_knowledge.py    # Phases 2-5: Knowledge extraction
python scripts/build_graph.py           # Phase 7: Neo4j ingestion
python scripts/validate_graph.py       # Phase 8: Graph validation
```

## Testing

Run all tests:
```bash
pytest tests/
```

Run specific test:
```bash
pytest tests/test_pdf_extraction.py
```

## Source Document

- **Document**: ICMR Atrial Fibrillation Standard Treatment Workflow
- **Condition**: Atrial Fibrillation
- **ICD-11**: BC81.31
- **Date**: January 2026
- **Location**: `data/source/atrial_fibrillation.pdf`

## Progress

See `PROJECT_PROGRESS.md` for detailed implementation status.
