# Medical Knowledge Graph

A modular Python application for constructing and querying medical knowledge graphs from clinical treatment workflow documents using LlamaParse, LangChain, Gemini, and Neo4j.

## Features

- **PDF Extraction**: Parse medical PDFs using LlamaCloud with agentic tier
- **Page-Level Documents**: Create LangChain Documents preserving page metadata
- **Graph Extraction**: Extract entities and relationships using LLMGraphTransformer with Gemini
- **Graph Validation**: Basic validation of nodes and relationships
- **Neo4j Storage**: Persist knowledge graphs with source document references
- **Natural Language Querying**: Query the graph using GraphCypherQAChain

## Technology Stack

- Python 3.10+
- LlamaCloud (`llama-cloud`) for PDF extraction
- LangChain for document management
- Gemini using `langchain-google-genai`
- `LLMGraphTransformer` for entity and relationship extraction
- `langchain-neo4j` for Neo4j integration
- Neo4j as the graph database

## Project Structure

```
medical_kg/
├── config/
│   ├── __init__.py
│   └── settings.py           # Configuration management
├── extraction/
│   ├── __init__.py
│   ├── pdf_parser.py         # LlamaCloud PDF parsing
│   └── document_builder.py   # LangChain Document creation
├── graph/
│   ├── __init__.py
│   ├── graph_extractor.py    # LLM-based graph extraction
│   ├── graph_validator.py    # Graph validation
│   ├── neo4j_storage.py      # Neo4j persistence
│   └── graph_retriever.py    # Natural language querying
├── tests/
│   ├── __init__.py
│   ├── test_config.py
│   ├── test_document_builder.py
│   └── test_graph_validator.py
├── data/
│   ├── source/               # Source PDFs
│   └── extracted/            # Extracted files
├── main.py                   # Main entry point
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variables template
└── .gitignore
```

## Setup Instructions

### 1. Prerequisites

- Python 3.10 or higher
- Neo4j database (local or cloud instance)
- LlamaCloud API key
- Google Gemini API key

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env` with your values:

```env
# LlamaCloud API Configuration
LLAMA_CLOUD_API_KEY=your_llama_cloud_api_key_here

# Google Gemini API Configuration
GOOGLE_API_KEY=your_google_api_key_here
GEMINI_MODEL=gemini-2.0-flash-exp

# Neo4j Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password_here
NEO4J_DATABASE=neo4j

# Logging Configuration
LOG_LEVEL=INFO
LOG_FILE=logs/application.log

# Processing Configuration
BATCH_SIZE=100
MAX_RETRIES=3
```

### 4. Start Neo4j

If using local Neo4j:

```bash
# Using Docker
docker run -d \
  --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/your_password \
  neo4j:latest
```

Or install Neo4j Desktop and start a database.

### 5. Validate Configuration

```bash
python main.py --validate-config
```

## Usage

### Knowledge Graph Construction

Construct a knowledge graph from a PDF:

```bash
python main.py --construct --pdf data/source/atrial_fibrillation.pdf
```

Use existing extractions (skip re-parsing):

```bash
python main.py --construct --pdf data/source/atrial_fibrillation.pdf --use-existing --extraction-dir data/extracted
```

Clear graph before storing new data:

```bash
python main.py --construct --pdf data/source/atrial_fibrillation.pdf --clean-graph
```

### Knowledge Graph Retrieval

Query the knowledge graph with a natural language question:

```bash
python main.py --query "What are the symptoms of atrial fibrillation?"
```

Start interactive query session:

```bash
python main.py --interactive
```

### Graph Statistics

View graph statistics:

```bash
python main.py --stats
```

## Example Queries

### Medical Knowledge Queries

```bash
# Symptoms
python main.py --query "What are the symptoms of atrial fibrillation?"

# Risk factors
python main.py --query "What are the risk factors for atrial fibrillation?"

# Treatments
python main.py --query "What medications are used to treat atrial fibrillation?"

# Diagnostic tests
python main.py --query "What diagnostic tests are recommended for atrial fibrillation?"

# Management protocols
python main.py --query "How is atrial fibrillation managed at a primary health center?"

# Stroke risk
python main.py --query "What is the CHA2DS2-VASc score used for?"

# Bleeding risk
python main.py --query "What factors increase bleeding risk in atrial fibrillation patients?"
```

### Example Cypher Queries

```cypher
// Find all disease entities
MATCH (d:Disease) RETURN d LIMIT 10;

// Find all symptoms related to a specific disease
MATCH (d:Disease {name: "Atrial Fibrillation"})-[:HAS_SYMPTOM]->(s:Symptom)
RETURN s;

// Find all medications for a disease
MATCH (d:Disease)-[:TREATED_WITH]->(m:Medication)
RETURN d.name, m.name;

// Find all risk factors
MATCH (d:Disease)-[:HAS_RISK_FACTOR]->(r:RiskFactor)
RETURN d.name, r.name;

// Count nodes by type
MATCH (n) RETURN labels(n) as type, count(n) as count;

// Count relationships by type
MATCH ()-[r]->() RETURN type(r) as type, count(r) as count;
```

## Testing

Run the test suite:

```bash
pytest tests/ -v
```

Run specific test file:

```bash
pytest tests/test_config.py -v
```

## Workflow Overview

### Construction Workflow

```
PDF → LlamaParse → Markdown/Text/Items → Page-level Documents →
Gemini → LLMGraphTransformer → GraphDocuments → Validation → Neo4j
```

1. **PDF Parsing**: Upload and parse PDF using LlamaCloud agentic tier
2. **Document Building**: Create one LangChain Document per page with metadata
3. **Graph Extraction**: Use LLMGraphTransformer with Gemini to extract entities and relationships
4. **Validation**: Validate nodes and relationships (ID, type, source/target)
5. **Storage**: Store in Neo4j with source document references

### Retrieval Workflow

```
User Question → Gemini → GraphCypherQAChain → Neo4j →
Retrieved Context → Answer
```

1. **Question Input**: Receive natural language question
2. **Cypher Generation**: Generate Cypher query using Gemini
3. **Query Execution**: Execute Cypher in Neo4j
4. **Context Retrieval**: Retrieve relevant graph context
5. **Answer Generation**: Generate answer grounded in retrieved information

## Module Details

### config/settings.py

Centralized configuration management using environment variables and python-dotenv.

### extraction/pdf_parser.py

Handles PDF upload and parsing using LlamaCloud API with retry logic.

### extraction/document_builder.py

Creates LangChain Documents from parsed content, preserving page-level metadata.

### graph/graph_extractor.py

Extracts knowledge graphs using LLMGraphTransformer with dynamic entity/relationship extraction.

### graph/graph_validator.py

Validates nodes and relationships for basic data integrity.

### graph/neo4j_storage.py

Handles Neo4j connection, batch storage, and graph statistics.

### graph/graph_retriever.py

Provides natural language querying using GraphCypherQAChain.

## Notes

- Documents are processed independently for page-level traceability
- Cross-page relationship extraction can be added as an enhancement
- The implementation is modular and scalable for processing multiple documents
- Source document references and page numbers are preserved throughout the pipeline
- Never fabricates medical information - all answers are grounded in retrieved graph data

## License

This project is for educational and research purposes.
