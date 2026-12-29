"""Graph extractor using LLMGraphTransformer for entity and relationship extraction."""

import logging
from typing import List, Optional

from langchain_core.documents import Document
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_experimental.graph_transformers import LLMGraphTransformer
from .models import ExtractionResult
from langchain_core.prompts import ChatPromptTemplate
from .prompts import system_prompt
from langchain_neo4j.graphs.graph_document import (
    Node,
    Relationship,
    GraphDocument
)

from config.settings import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class GraphExtractor:
    """Extract knowledge graphs from documents using LLM."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.0
    ):
        """
        Initialize graph extractor.

        Args:
            api_key: Google API key. If None, uses settings.
            model: Gemini model name. If None, uses settings.
            temperature: LLM temperature for extraction
        """
        self.api_key = api_key or settings.GOOGLE_API_KEY
        self.model = model or settings.GEMINI_MODEL
        self.temperature = temperature

        if not self.api_key:
            raise ValueError("Google API key is required")

        # Initialize Gemini LLM
        self.llm = ChatGoogleGenerativeAI(
            model=self.model,
            temperature=self.temperature,
            api_key=self.api_key
        )
        logger.info(f"Initialized Gemini model: {self.model}")
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", "{document}")
        ])

        structured_llm = self.llm.with_structured_output(ExtractionResult)

        self.extraction_chain = prompt | structured_llm

        # Initialize graph transformer
        self.transformer = LLMGraphTransformer(llm=self.llm)
        logger.info("Initialized LLMGraphTransformer")

    def extract_graph_documents(
        self,
        documents: List[Document]
    ) -> List[GraphDocument]:
        """
        Extract graph documents from LangChain documents.

        This method uses LLMGraphTransformer to dynamically extract
        medical entities and relationships including:
        - Diseases
        - Symptoms
        - Risk factors
        - Medications
        - Procedures
        - Diagnostic tests
        - Treatments
        - Complications
        - Clinical parameters

        Args:
            documents: List of LangChain Documents

        Returns:
            List of GraphDocument objects
        """
        if not documents:
            logger.warning("No documents provided for extraction")
            return []

        logger.info(f"Extracting graph from {len(documents)} documents")

        try:
            graph_documents = self.convert_to_graph_documents(documents=documents)
            logger.info(f"Extracted {len(graph_documents)} graph documents")

            # Log statistics
            total_nodes = sum(len(gd.nodes) for gd in graph_documents)
            total_relationships = sum(len(gd.relationships) for gd in graph_documents)
            logger.info(f"Total nodes: {total_nodes}, Total relationships: {total_relationships}")

            return graph_documents

        except Exception as e:
            logger.error(f"Error during graph extraction: {e}", exc_info=True)
            raise

    def extract_graph_documents_batched(
        self,
        documents: List[Document],
        batch_size: Optional[int] = None
    ) -> List:
        """
        Extract graph documents in batches for better memory management.

        Args:
            documents: List of LangChain Documents
            batch_size: Number of documents per batch. If None, uses settings.BATCH_SIZE

        Returns:
            List of GraphDocument objects
        """
        if not documents:
            logger.warning("No documents provided for batched extraction")
            return []

        batch_size = batch_size or settings.BATCH_SIZE
        all_graph_documents = []

        logger.info(f"Processing {len(documents)} documents in batches of {batch_size}")

        for i in range(0, len(documents), batch_size):
            batch = documents[i:i + batch_size]
            logger.info(f"Processing batch {i // batch_size + 1}/{(len(documents) - 1) // batch_size + 1}")

            try:
                batch_graph_docs = self.extract_graph_documents(batch)
                all_graph_documents.extend(batch_graph_docs)
            except Exception as e:
                logger.error(f"Error processing batch {i // batch_size + 1}: {e}")
                # Continue with next batch even if one fails

        logger.info(f"Batched extraction complete. Total graph documents: {len(all_graph_documents)}")
        return all_graph_documents

    def extract_with_page_context(
        self,
        documents: List[Document]
    ) -> List[GraphDocument]:
        """
        Extract graph documents while preserving page-level context.

        This method processes documents individually to maintain
        page-level traceability in the extracted graph.

        Args:
            documents: List of LangChain Documents

        Returns:
            List of GraphDocument objects with page context
        """
        if not documents:
            logger.warning("No documents provided for page-context extraction")
            return []

        all_graph_documents = []

        for i, doc in enumerate(documents, start=1):
            page_number = doc.metadata.get("page_number", "unknown")
            source = doc.metadata.get("source", "unknown")

            logger.info(f"Processing document {i}/{len(documents)} (page {page_number}, source: {source})")

            try:
                # Process single document
                graph_docs = self.extract_graph_documents([doc])
                all_graph_documents.extend(graph_docs)
            except Exception as e:
                logger.error(f"Error processing document {i} (page {page_number}): {e}")
                continue

        logger.info(f"Page-context extraction complete. Total graph documents: {len(all_graph_documents)}")
        return all_graph_documents

    def get_extraction_stats(self, graph_documents: List) -> dict:
        """
        Get statistics about extracted graph documents.

        Args:
            graph_documents: List of GraphDocument objects

        Returns:
            Dictionary with extraction statistics
        """
        stats = {
            "num_graph_documents": len(graph_documents),
            "total_nodes": 0,
            "total_relationships": 0,
            "node_types": {},
            "relationship_types": {}
        }

        for gd in graph_documents:
            stats["total_nodes"] += len(gd.nodes)
            stats["total_relationships"] += len(gd.relationships)

            # Count node types
            for node in gd.nodes:
                node_type = node.type if hasattr(node, "type") else "unknown"
                stats["node_types"][node_type] = stats["node_types"].get(node_type, 0) + 1

            # Count relationship types
            for rel in gd.relationships:
                rel_type = rel.type if hasattr(rel, "type") else "unknown"
                stats["relationship_types"][rel_type] = stats["relationship_types"].get(rel_type, 0) + 1

        return stats

    def convert_to_graph_documents(self, documents: List[Document]) -> List[GraphDocument]:
        """
        Convert LangChain Documents to GraphDocuments using LLMGraphTransformer.

        Args:
            documents: List of LangChain Documents

        Returns:
            List of GraphDocument objects
        """
        graph_documents = []
        for document in documents:
            document_text = document.page_content

            from pydantic import ValidationError
            try:
                result = self.extraction_chain.invoke({
                    "document": document_text
                })
                validated_result = ExtractionResult.model_validate(result)
            except ValidationError as e:
                logger.error(f"Validation error for document {document.metadata.get('source', '')}: {e}")
                continue
            nodes = [
                Node(
                    id=entity.id,
                    type=entity.type,
                    properties={
                        "description": entity.description or "",
                        "aliases": entity.aliases,
                        **entity.properties,
                        "evidence": entity.evidence or "",
                        "source": document.metadata.get("source", ""),
                        "source_path": document.metadata.get("source_path", ""),
                        "source_page": document.metadata.get("page_number", "")
                    }
                )
                for entity in validated_result.entities
            ]

            node_lookup = {node.id: node for node in nodes}

            rels = [
                Relationship(
                    source=node_lookup[rel.source],
                    target=node_lookup[rel.target],
                    type=rel.type,
                    properties={
                        **rel.properties,
                        "evidence": rel.evidence,
                        "source_page": rel.source_page
                    }
                )
                for rel in validated_result.relationships
                if rel.source in node_lookup and rel.target in node_lookup
            ]

            graph_document = GraphDocument(
                nodes=nodes,
                relationships=rels,
                source=Document(
                    page_content=document_text,
                    metadata={
                        "source": document.metadata.get("source", ""),
                        "page": document.metadata.get("page_number", "")
                    }
                )
            )

            graph_documents.append(graph_document)

        logger.info(f"Graph Documents: {graph_documents}")
        return graph_documents