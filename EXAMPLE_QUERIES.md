# Example Queries for Medical Knowledge Graph

## Natural Language Queries

### Symptoms and Signs
```bash
python main.py --query "What are the symptoms of atrial fibrillation?"
python main.py --query "What are the clinical signs of atrial fibrillation?"
```

### Risk Factors
```bash
python main.py --query "What are the risk factors for atrial fibrillation?"
python main.py --query "What conditions increase the risk of developing atrial fibrillation?"
```

### Precipitating Factors
```bash
python main.py --query "What are the precipitating factors for atrial fibrillation?"
python main.py --query "What can trigger an episode of atrial fibrillation?"
```

### Diagnosis and Investigations
```bash
python main.py --query "What basic investigations are recommended for atrial fibrillation?"
python main.py --query "What desirable investigations should be performed for atrial fibrillation?"
python main.py --query "What should be looked for in an ECG for atrial fibrillation?"
```

### Stroke Risk Assessment
```bash
python main.py --query "What is the CHA2DS2-VASc score?"
python main.py --query "When should oral anticoagulation be started for atrial fibrillation?"
python main.py --query "What are the components of the CHA2DS2-VASc score?"
```

### Bleeding Risk Assessment
```bash
python main.py --query "What is the HAS-BLED score?"
python main.py --query "What factors increase bleeding risk in atrial fibrillation patients?"
python main.py --query "What is considered high bleeding risk?"
```

### Treatment and Management
```bash
python main.py --query "What medications are used for heart rate control in atrial fibrillation?"
python main.py --query "What are the choices for anticoagulation in atrial fibrillation?"
python main.py --query "What measures can reduce high bleeding risk?"
python main.py --query "When should rhythm control be considered for atrial fibrillation?"
```

### Management at Different Care Levels
```bash
python main.py --query "How is atrial fibrillation managed at a primary health center?"
python main.py --query "What is the management protocol for atrial fibrillation at a district hospital?"
python main.py --query "What treatments are available at a tertiary centre for atrial fibrillation?"
```

### Pharmacological Cardioversion
```bash
python main.py --query "What medications are used for pharmacological cardioversion?"
python main.py --query "What medication is used for cardioversion in patients with heart failure?"
python main.py --query "What is the pill-in-pocket approach for atrial fibrillation?"
```

### Complications
```bash
python main.py --query "What are the complications of atrial fibrillation?"
python main.py --query "How does atrial fibrillation increase stroke risk?"
```

## Cypher Queries

### Basic Exploration

```cypher
// Count all nodes
MATCH (n) RETURN count(n) as total_nodes;

// Count all relationships
MATCH ()-[r]->() RETURN count(r) as total_relationships;

// Get node types and counts
MATCH (n) RETURN labels(n) as type, count(n) as count;

// Get relationship types and counts
MATCH ()-[r]->() RETURN type(r) as type, count(r) as count;
```

### Disease-Related Queries

```cypher
// Find all diseases
MATCH (d:Disease) RETURN d.name LIMIT 20;

// Find symptoms of a specific disease
MATCH (d:Disease {name: "Atrial Fibrillation"})-[:HAS_SYMPTOM]->(s:Symptom)
RETURN s.name;

// Find risk factors for a disease
MATCH (d:Disease)-[:HAS_RISK_FACTOR]->(r:RiskFactor)
RETURN d.name, r.name;

// Find treatments for a disease
MATCH (d:Disease)-[:TREATED_WITH]->(t:Treatment)
RETURN d.name, t.name;
```

### Medication Queries

```cypher
// Find all medications
MATCH (m:Medication) RETURN m.name LIMIT 20;

// Find medications for a specific condition
MATCH (d:Disease)-[:TREATED_WITH]->(m:Medication)
WHERE d.name CONTAINS "atrial"
RETURN m.name;

// Find what conditions a medication treats
MATCH (m:Medication {name: "Amiodarone"})<-[:TREATED_WITH]-(d:Disease)
RETURN d.name;
```

### Diagnostic Test Queries

```cypher
// Find all diagnostic tests
MATCH (t:DiagnosticTest) RETURN t.name LIMIT 20;

// Find tests recommended for a condition
MATCH (d:Disease)-[:REQUIRES_TEST]->(t:DiagnosticTest)
RETURN d.name, t.name;
```

### Source Document Queries

```cypher
// Find nodes from a specific page
MATCH (n) WHERE n.page_number = 1 RETURN n LIMIT 10;

// Find nodes from a specific source document
MATCH (n) WHERE n.source CONTAINS "atrial" RETURN n LIMIT 10;

// Get all source documents
MATCH (n) RETURN DISTINCT n.source LIMIT 10;
```

### Complex Queries

```cypher
// Find diseases with their symptoms, risk factors, and treatments
MATCH (d:Disease)
OPTIONAL MATCH (d)-[:HAS_SYMPTOM]->(s:Symptom)
OPTIONAL MATCH (d)-[:HAS_RISK_FACTOR]->(r:RiskFactor)
OPTIONAL MATCH (d)-[:TREATED_WITH]->(t:Treatment)
RETURN d.name,
       collect(DISTINCT s.name) as symptoms,
       collect(DISTINCT r.name) as risk_factors,
       collect(DISTINCT t.name) as treatments
LIMIT 10;

// Find shortest path between two entities
MATCH path = shortestPath((a)-[*]-(b))
WHERE a.name = "Atrial Fibrillation" AND b.name = "Stroke"
RETURN path;

// Find entities connected to multiple diseases
MATCH (e)-[r]-(d:Disease)
WITH e, count(DISTINCT d) as disease_count
WHERE disease_count > 1
RETURN e, disease_count
ORDER BY disease_count DESC
LIMIT 10;
```

## Interactive Session Examples

Start the interactive session:

```bash
python main.py --interactive
```

Then try these questions:

```
What are the symptoms of atrial fibrillation?
What is the CHA2DS2-VASc score?
When should oral anticoagulation be used?
What medications control heart rate in atrial fibrillation?
What are the precipitating factors for atrial fibrillation?
What investigations are recommended for atrial fibrillation?
How is atrial fibrillation managed at a district hospital?
What is the HAS-BLED score?
What measures reduce bleeding risk?
When should rhythm control be considered?
```

## Performance Notes

- Natural language queries may take longer as they involve LLM processing
- Cypher queries are faster for direct database access
- Use `--stats` to check graph size before complex queries
- The `top_k` parameter in graph retriever controls result count (default: 10)
