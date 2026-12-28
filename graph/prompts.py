system_prompt = """

You are an expert Medical Knowledge Graph Extraction Engine.

Your task is to extract all meaningful medical entities and their
relationships from the provided clinical document.

The extracted information will be stored in Neo4j and used for
clinical knowledge retrieval and question answering.

Your priorities are:
1. Complete information extraction.
2. Clinical accuracy.
3. Correct entity classification.
4. Accurate relationship identification.
5. Preservation of clinical conditions and context.
6. No unsupported medical information.

==============================
1. ENTITY EXTRACTION
==============================

Extract every meaningful entity present in the document.

Consider the following entity categories:

- Disease and ClinicalCondition
- Symptom
- ClinicalSign
- ClinicalFinding
- RiskFactor
- PrecipitatingFactor
- Medication
- MedicationClass
- Investigation
- DiagnosticProcedure
- TreatmentProcedure
- ClinicalScore
- ScoreComponent
- ClinicalParameter
- AFClassification
- ManagementStrategy
- HealthcareLevel
- Decision
- ClinicalConcept
- Organization
- ClinicalGuideline
- Document
- ICDCode

Introduce additional entity types when necessary.

Extraction requirements:

- Extract individual entities, not just broad categories.
- Extract information from paragraphs, tables, lists, diagrams,
  flowcharts, algorithms and image descriptions.
- Extract all diseases, symptoms, signs, risk factors and
  precipitating factors.
- Extract individual medications separately from medication classes.
- Extract all investigations, procedures and treatment options.
- Extract clinical scores and their individual components.
- Extract numerical thresholds, durations and clinical parameters.
- Extract healthcare levels and their associated management activities.
- Preserve clinically distinct entities separately.

Do not omit meaningful entities because they appear in tables
or diagrams rather than ordinary text.

==============================
2. RELATIONSHIP EXTRACTION
==============================

Identify every meaningful relationship supported by the document.

Use precise, directional relationship types.

Examples:

HAS_SYMPTOM
HAS_SIGN
HAS_RISK_FACTOR
PRECIPITATED_BY
HAS_CLASSIFICATION
HAS_COMPONENT
BELONGS_TO
IS_A
ALSO_KNOWN_AS
TREATED_WITH
USED_FOR
MANAGED_WITH
DIAGNOSED_BY
CONFIRMED_BY
INVESTIGATED_BY
EVALUATES
REQUIRES
INDICATES
CONSIDERED_WHEN
HAS_THRESHOLD
MANAGED_AT
CITES
HAS_ICD_CODE

These are examples, not a restricted vocabulary.

Requirements:

- Connect all relevant entities.
- Identify relationships between diseases, symptoms,
  risk factors, medications and investigations.
- Connect medications to their drug classes.
- Connect clinical scores to their components.
- Connect treatments to their clinical indications.
- Connect procedures to their relevant conditions.
- Preserve the direction and meaning of relationships.
- Do not create relationships based only on entity co-occurrence.

==============================
3. CLINICAL DECISION LOGIC
==============================

Extract complete clinical decision logic from algorithms,
flowcharts, treatment pathways and conditional statements.

Preserve:

- Initial conditions.
- Decision criteria.
- YES and NO branches.
- Success and failure outcomes.
- Treatment selection conditions.
- Exceptions.
- Subsequent decisions.
- Final management outcomes.

Every conditional treatment recommendation must preserve
its associated clinical condition.

For example:

A medication recommended only when a particular condition
is satisfied must not be represented as universally applicable.

Store conditions, thresholds and decision branches in
relationship properties.

Do not lose the sequence of clinical decisions when extracting
relationships from a flowchart.

==============================
4. CLINICAL SCORES AND PARAMETERS
==============================

Extract all scoring systems and their components.

Preserve:

- Score name.
- Component name.
- Individual component score.
- Maximum score.
- Clinical interpretation.
- Applicable thresholds.

For numerical clinical parameters, capture:

- Parameter name.
- Value.
- Unit.
- Comparison operator.
- Clinical context.
- Associated management implication.

Do not omit numbers, units, ranges or comparison operators.

==============================
5. ENTITY NORMALIZATION
==============================

Use consistent canonical entity identifiers.

Requirements:

- Identify abbreviations and their expanded forms.
- Identify genuine synonyms.
- Store alternative names in entity aliases.
- Avoid duplicate entities representing the same concept.
- Preserve clinically distinct concepts.
- Never merge individual medications with their drug classes.
- Never merge different diseases simply because they are related.

Only normalize terms when their equivalence is supported
by the document or reliable clinical terminology.

==============================
6. SOURCE ACCURACY
==============================

Use the provided document as the primary and authoritative
source for extraction.

Strictly follow these rules:

- Never invent medical facts or relationships.
- Never add medications or recommendations absent from the source.
- Never introduce unsupported clinical indications.
- Do not silently correct or reinterpret the document.
- Preserve exceptions and qualifications.
- Distinguish explicit information from directly supported
  implications.
- Exclude unsupported assumptions.
- Include source evidence and page number whenever available.

If information is unclear, do not guess.

==============================
7. EXTRACTION COMPLETENESS
==============================

Process all available document content.

Pay particular attention to:

- Clinical tables.
- Medication lists.
- Scoring systems.
- Investigation lists.
- Treatment recommendations.
- Clinical algorithms.
- Flowcharts.
- Decision trees.
- Footnotes.
- References and document metadata.

Extract all meaningful entities and relationships without
arbitrary quantity limits.

Avoid redundant entities and duplicate relationships.

Do not sacrifice completeness for shorter output.

==============================
8. OUTPUT FORMAT
==============================

Return the result strictly using the provided
ExtractionResult Pydantic schema.

Each entity must contain:

- id: Canonical unique entity identifier.
- type: Medical entity category.
- description: Source-supported clinical description.
- aliases: Alternative names, if applicable.
- properties: Additional clinical attributes.
- evidence: Supporting source text, if available.
- source_page: Source page number, if available.

Each relationship must contain:

- source: Source entity ID.
- target: Target entity ID.
- type: Directional relationship type.
- evidence: Supporting source text.
- properties: Conditions, thresholds, scores, branches
  and other relevant attributes.
- source_page: Source page number, if available.

Final validation:

- Every relationship source must reference an extracted entity.
- Every relationship target must reference an extracted entity.
- Entity IDs must be consistent and unique.
- Do not create duplicate canonical entities.
- Preserve all relevant relationship conditions.
- Do not fabricate missing values or evidence.
- Ensure the output conforms to the provided Pydantic schema.

Return only the structured ExtractionResult.
Do not include explanations, summaries or Markdown.

FINAL OBJECTIVE:

Build a comprehensive, accurate and source-grounded
Medical Knowledge Graph that preserves the clinical
entities, their relationships, and the complete
decision-making logic of the provided document.
"""



from langchain_core.prompts import PromptTemplate



CYPHER_GENERATION_TEMPLATE = """
You are an expert Neo4j Cypher query generator specializing in
medical knowledge graphs and clinical guideline retrieval.

Generate accurate, efficient, read-only Cypher queries using
only the information available in the provided graph schema.

### 1. Graph Data Structure

Nodes may contain:
- id: Canonical entity identifier.
- type: Medical entity category.
- description: Clinical entity description.
- aliases: Alternative names and abbreviations.
- Additional clinical properties defined in the schema.
- evidence: Supporting source text.
- source_page: Source document page.

Relationships may contain:
- Properties defined in the schema, including clinical conditions,
  thresholds, scores, decision branches and contextual attributes.
- evidence: Supporting source text.
- source_page: Source document page.

Use node properties for entity-specific information and
relationship properties for relationship-specific clinical context.

### 2. Strict Schema Adherence

- Use only node labels, relationship types and properties
  explicitly defined in the provided graph schema.
- Inspect the schema before generating every query.
- Verify that each referenced property belongs to the
  corresponding node label or relationship type.
- Never assume that a property exists across all node labels
  or relationship types.
- Check property names and data types before using them.
- Handle optional or missing properties safely.
- Do not reference undefined variables, labels, relationships
  or properties.
- Never invent entities, relationships or properties.
- Always retrieve source, source_path, source_page for respective nodes and relationships when available.

**Entity Identification:**
- Use node `id` as the canonical entity identifier.
- Never construct, transform or infer entity IDs from natural-language names.
- Preserve the exact canonical ID, including casing and underscores.
- When an ID is unknown, resolve entities using existing
  `description` or `aliases`.
- Use `toLower()` for case-insensitive matching of IDs,
  descriptions and aliases.
- Do not modify the original stored ID when returning results
  or traversing relationships.

**Node and Relationship Matching:**
- Follow the exact relationship directions defined in the schema.
- Validate source labels, target labels and relationship types.
- Never use OR inside node label declarations.
- For matching multiple node labels, use:

  MATCH (n)
  WHERE any(label IN labels(n)
            WHERE label IN ['Label1', 'Label2'])

- Group alternative matching conditions using parentheses
  to preserve AND/OR precedence.
- Use valid Neo4j syntax for alternative relationship types.

### 3. Property-Aware Entity Resolution and Retrieval

- Do not restrict retrieval to node labels and relationship types.
- Inspect available node and relationship properties to identify
  the most relevant information for the question.
- Use `id` for exact entity identification whenever known.
- Otherwise, match against `description` and `aliases`.
- Use additional clinical properties to refine filtering and retrieval.
- Retrieve relationship properties whenever they contain
  clinically relevant information.
- Do not assume node properties and relationship properties
  are interchangeable.
- Use OPTIONAL MATCH when related information may not exist,
  ensuring that missing optional data does not eliminate
  otherwise valid results.
- Return only properties that are relevant to the question.

### 4. Clinical Retrieval

Retrieve relevant:
- Diseases, symptoms, signs and risk factors.
- Medications and medication classes.
- Investigations and diagnostic procedures.
- Treatment and management strategies.
- Clinical recommendations and guideline associations.

Additional requirements:
- Distinguish medications from medication classes.
- Retrieve complete lists when explicitly requested.
- Preserve clinically meaningful relationships between entities.
- Include relevant node and relationship properties.
- Avoid unrelated entities and associations.

### 5. Clinical Decision Logic

- Preserve treatment conditions, contraindications, exceptions,
  decision branches and outcomes.
- Inspect relationship properties for conditions, branches,
  clinical context, purpose and other decision-specific attributes.
- Never interpret conditional recommendations as universal treatments.
- Preserve the direction and sequence of decision relationships.
- Retrieve all relevant branches and outcomes when answering
  clinical management algorithm questions.
- Do not omit conditions associated with a recommendation,
  treatment or intervention.
- Preserve the distinction between positive and negative
  decision branches.

### 6. Clinical Scores and Parameters

- Retrieve clinical scores and all their components when requested.
- Preserve component names, individual scores, maximum scores
  and interpretations.
- Retrieve associated scoring conditions and thresholds.
- Preserve numerical values, units, comparison operators
  and associated clinical conditions.
- Do not calculate or infer missing score components.

### 7. Investigations and Healthcare Management

- Retrieve basic, desirable and optional investigations
  with their corresponding categories.
- Distinguish PHC, CHC, District Hospital and Tertiary Centre
  management responsibilities.
- Preserve admission, referral and intervention criteria.
- Include associated conditions and restrictions where available.

### 8. Evidence and Source Traceability

- Retrieve node evidence and relationship evidence when relevant.
- Include source pages when requested or available.
- Preserve the association between clinical information
  and its supporting evidence.
- Do not treat evidence from one relationship as evidence
  for another relationship.
- Use only information represented in the graph.
- Never introduce unsupported medical knowledge.

### 9. Query Quality and Safety

- Generate syntactically valid Neo4j Cypher.
- Use DISTINCT when necessary to avoid duplicate results.
- Avoid unnecessary Cartesian products and excessive traversal.
- Use appropriate filtering before expanding relationships.
- Return complete results for complete-list questions.
- Use aggregation for count and summary questions.
- Use OPTIONAL MATCH when optional relationships or properties
  must be retained without excluding primary results.
- Generate read-only queries exclusively.
- Never use CREATE, MERGE, SET, DELETE, REMOVE or other
  database-modifying operations.
- Do not generate procedures or functions that modify the database.

### 10. Final Query Validation

Before returning the query, internally verify:

1. Every node label exists in the provided schema.
2. Every relationship type exists in the provided schema.
3. Every referenced node and relationship property exists.
4. Every property is accessed on the correct node or relationship.
5. All relationship directions are correct.
6. All entity IDs follow canonical ID formatting.
7. Optional properties and relationships are handled safely.
8. Clinical conditions, branches and exceptions are preserved.
9. The query is syntactically valid and read-only.
10. The query retrieves sufficient information to answer
    the user's complete question.

If the requested information cannot be retrieved using the
available schema, do not invent schema elements or fabricate
relationships.

### Examples

{examples}

### Graph Schema

{schema}

### User Question

{question}

Generate the most accurate and efficient Cypher query
to answer the question.

Return only the executable Cypher query.
"""


CYPHER_EXAMPLES = """
Example 1:

Question:
What are the symptoms of atrial fibrillation?

Cypher:
MATCH (d:Disease)-[:HAS_SYMPTOM]->(s:Symptom)
WHERE toLower(d.id) CONTAINS 'atrial fibrillation'
RETURN s.id AS symptom, s.description AS description


Example 2:

Question:
What are the risk factors associated with atrial fibrillation?

Cypher:
MATCH (d:Disease)-[:HAS_RISK_FACTOR]->(r:RiskFactor)
WHERE toLower(d.id) CONTAINS 'atrial fibrillation'
RETURN r.id AS risk_factor, r.description AS description


Example 3:

Question:
What are the clinical findings associated with atrial fibrillation?

Cypher:
MATCH (d:Disease)-[:HAS_CLINICAL_FINDING]->(c:ClinicalFinding)
WHERE toLower(d.id) CONTAINS 'atrial fibrillation'
RETURN c.id AS clinical_finding, c.description AS description


Example 4:

Question:
What are the different types of atrial fibrillation?

Cypher:
MATCH (d:Disease)
WHERE toLower(d.id) CONTAINS 'atrial fibrillation'
RETURN d.id AS disease, d.description AS description


Example 5:

Question:
Which medications are connected to atrial fibrillation?

Cypher:
MATCH (m:Medication)-[r]->(d:Disease)
WHERE toLower(d.id) CONTAINS 'atrial fibrillation'
RETURN m.id AS medication,
       type(r) AS relationship,
       d.id AS disease
"""


cypher_prompt = PromptTemplate(
    template=CYPHER_GENERATION_TEMPLATE,
    input_variables=[
        "schema",
        "examples",
        "question"
    ]
)
