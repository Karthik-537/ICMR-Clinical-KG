"""Main entry point for Medical Knowledge Graph application.

Supports two independent workflows:
1. Knowledge graph construction from PDF documents
2. Knowledge graph retrieval via natural language queries
"""

import argparse
import logging
import sys
from pathlib import Path

from config.settings import settings
from extraction.pdf_parser import PDFParser
from extraction.document_builder import DocumentBuilder
from graph.graph_extractor import GraphExtractor
from graph.graph_validator import GraphValidator
from graph.neo4j_storage import Neo4jStorage
from graph.graph_retriever import GraphRetriever

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def construct_knowledge_graph(
    pdf_path: Path,
    use_existing_extraction: bool = False,
    extraction_dir: Path = None,
    clean_graph: bool = False
) -> dict:
    """
    Construct knowledge graph from PDF document.

    Workflow:
    PDF → LlamaParse → Markdown/Text/Items → Page-level Documents →
    Gemini → LLMGraphTransformer → GraphDocuments → Validation → Neo4j

    Args:
        pdf_path: Path to PDF file
        use_existing_extraction: If True, use previously extracted files
        extraction_dir: Directory with existing extractions
        clean_graph: If True, clear graph before storing

    Returns:
        Dictionary with construction statistics
    """
    logger.info("=" * 80)
    logger.info("Starting Knowledge Graph Construction")
    logger.info("=" * 80)

    stats = {
        "pdf_path": str(pdf_path),
        "extraction": {},
        "documents": 0,
        "graph_extraction": {},
        "validation": {},
        "storage": {}
    }

    # Step 1: Parse PDF
    if use_existing_extraction and extraction_dir:
        logger.info(f"Using existing extractions from: {extraction_dir}")
        markdown_path = extraction_dir / f"{pdf_path.stem}.md"
        parse_result = None
    else:
        logger.info("Parsing PDF with LlamaCloud")
        parser = PDFParser()
        exported_files = parser.parse_and_export(pdf_path)
        stats["extraction"] = {k: str(v) for k, v in exported_files.items()}

        # Get parse result for document building
        file = parser.upload_pdf(pdf_path)
        parse_result = parser.parse_pdf(file.id)
        markdown_path = exported_files.get("markdown")

    # Step 2: Build Documents
    logger.info("Building LangChain Documents")
    doc_builder = DocumentBuilder()

    if parse_result is not None:
        documents = doc_builder.build_documents(
            parse_result=parse_result,
            source_pdf=pdf_path
        )
    else:
        documents = doc_builder.build_documents(
            markdown_path=markdown_path,
            source_pdf=pdf_path
        )

    stats["documents"] = len(documents)
    logger.info(f"Created {len(documents)} page-level documents")

    if not documents:
        logger.error("No documents created. Aborting construction.")
        return stats

    # Step 3: Extract Graph
    logger.info("Extracting knowledge graph with Gemini")
    graph_extractor = GraphExtractor()

    # Use page-context extraction for better traceability
    graph_documents = graph_extractor.extract_with_page_context(documents)
    extraction_stats = graph_extractor.get_extraction_stats(graph_documents)
    stats["graph_extraction"] = extraction_stats

    logger.info(f"Extracted {extraction_stats['total_nodes']} nodes and "
                f"{extraction_stats['total_relationships']} relationships")

    # Step 4: Validate Graph
    # logger.info("Validating graph documents")
    # validator = GraphValidator()
    # validation_result = validator.validate_graph_documents(graph_documents)
    # stats["validation"] = {
    #     "valid_nodes": validation_result["valid_nodes"],
    #     "invalid_nodes": validation_result["invalid_nodes"],
    #     "valid_relationships": validation_result["valid_relationships"],
    #     "invalid_relationships": validation_result["invalid_relationships"]
    # }

    # Clean invalid entries
    # graph_documents = validator.clean_graph_documents(graph_documents)
    # logger.info("Cleaned invalid nodes and relationships")

    # Step 5: Store in Neo4j
    logger.info("Storing graph in Neo4j")
    storage = Neo4jStorage()

    if clean_graph:
        logger.warning("Clearing existing graph data")
        storage.clear_graph()

    storage.initialize_neo4j()
    storage_stats = storage.store_graph_documents_batched(graph_documents)
    stats["storage"] = storage_stats

    # Get final graph statistics
    final_stats = storage.get_graph_stats()
    stats["final_graph"] = final_stats

    logger.info("=" * 80)
    logger.info("Knowledge Graph Construction Complete")
    logger.info("=" * 80)
    logger.info(f"Final stats: {final_stats}")

    return stats


def retrieve_from_knowledge_graph(
    question: str,
    return_intermediate_steps: bool = True
) -> dict:
    """
    Retrieve information from knowledge graph using natural language query.

    Workflow:
    User Question → Gemini → GraphCypherQAChain → Neo4j →
    Retrieved Context → Answer

    Args:
        question: Natural language question
        return_intermediate_steps: Whether to return intermediate steps

    Returns:
        Dictionary with query results
    """
    logger.info("=" * 80)
    logger.info("Starting Knowledge Graph Retrieval")
    logger.info("=" * 80)

    result = {
        "question": question,
        "answer": "",
        "intermediate_steps": []
    }

    try:
        # Initialize retriever
        logger.info("Initializing graph retriever")
        retriever = GraphRetriever()
        retriever.initialize_qa_chain()

        # Execute query
        logger.info(f"Processing question: {question}")
        response = retriever.query(question, return_intermediate_steps)

        result["answer"] = response.get("answer", "")
        result["intermediate_steps"] = response.get("intermediate_steps", [])

        logger.info("=" * 80)
        logger.info("Query Complete")
        logger.info("=" * 80)
        logger.info(f"Answer: {result['answer'][:200]}...")

    except Exception as e:
        logger.error(f"Error during retrieval: {e}", exc_info=True)
        result["error"] = str(e)

    return result


def interactive_retrieval():
    """Run interactive retrieval session."""
    logger.info("Starting interactive retrieval session")
    print("\n" + "=" * 80)
    print("Medical Knowledge Graph - Interactive Query Mode")
    print("=" * 80)
    print("Type your questions about the medical knowledge graph.")
    print("Type 'quit' or 'exit' to end the session.\n")

    retriever = GraphRetriever()
    retriever.initialize_qa_chain()

    while True:
        try:
            question = input("\nYour question: ").strip()

            if not question:
                continue

            if question.lower() in ["quit", "exit", "q"]:
                print("Exiting interactive session.")
                break

            print("\nProcessing...")
            response = retriever.query(question, return_intermediate_steps=True)

            print(f"\nAnswer: {response['answer']}")

            if response.get("intermediate_steps"):
                print("\n--- Intermediate Steps ---")
                for step in response["intermediate_steps"]:
                    print(f"  {step}")

        except KeyboardInterrupt:
            print("\n\nExiting interactive session.")
            break
        except Exception as e:
            print(f"\nError: {e}")
            logger.error(f"Interactive query error: {e}", exc_info=True)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Medical Knowledge Graph - Construction and Retrieval"
    )

    # Construction arguments
    parser.add_argument(
        "--construct",
        action="store_true",
        help="Construct knowledge graph from PDF"
    )
    parser.add_argument(
        "--pdf",
        type=str,
        help="Path to PDF file for construction"
    )
    parser.add_argument(
        "--use-existing",
        action="store_true",
        help="Use existing extracted files instead of re-parsing"
    )
    parser.add_argument(
        "--extraction-dir",
        type=str,
        help="Directory with existing extractions"
    )
    parser.add_argument(
        "--clean-graph",
        action="store_true",
        help="Clear graph before storing new data"
    )

    # Retrieval arguments
    parser.add_argument(
        "--query",
        type=str,
        help="Natural language query for retrieval"
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Start interactive query session"
    )

    # Utility arguments
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Show graph statistics"
    )
    parser.add_argument(
        "--validate-config",
        action="store_true",
        help="Validate configuration"
    )

    args = parser.parse_args()

    # Validate configuration if requested
    if args.validate_config:
        if settings.validate():
            print("Configuration is valid.")
            sys.exit(0)
        else:
            print("Configuration validation failed.")
            sys.exit(1)

    # Show graph statistics if requested
    if args.stats:
        storage = Neo4jStorage()
        storage.initialize_neo4j()
        stats = storage.get_graph_stats()
        print("\nGraph Statistics:")
        print(f"  Nodes: {stats.get('node_count', 0)}")
        print(f"  Relationships: {stats.get('relationship_count', 0)}")
        print(f"  Node Labels: {stats.get('node_labels', [])}")
        print(f"  Relationship Types: {stats.get('relationship_types', [])}")
        sys.exit(0)

    # Construction workflow
    if args.construct:
        if not args.pdf:
            print("Error: --pdf argument required for construction")
            sys.exit(1)

        pdf_path = Path(args.pdf)
        if not pdf_path.exists():
            print(f"Error: PDF file not found: {pdf_path}")
            sys.exit(1)

        extraction_dir = Path(args.extraction_dir) if args.extraction_dir else None

        stats = construct_knowledge_graph(
            pdf_path=pdf_path,
            use_existing_extraction=args.use_existing,
            extraction_dir=extraction_dir,
            clean_graph=args.clean_graph
        )

        print("\nConstruction Statistics:")
        print(f"  Documents: {stats['documents']}")
        print(f"  Nodes extracted: {stats['graph_extraction'].get('total_nodes', 0)}")
        print(f"  Relationships extracted: {stats['graph_extraction'].get('total_relationships', 0)}")
        print(f"  Valid nodes: {stats['validation'].get('valid_nodes', 0)}")
        print(f"  Valid relationships: {stats['validation'].get('valid_relationships', 0)}")
        print(f"  Stored: {stats['storage'].get('stored', 0)}")
        print(f"  Failed: {stats['storage'].get('failed', 0)}")

        sys.exit(0)

    # Retrieval workflow
    if args.query:
        result = retrieve_from_knowledge_graph(args.query)
        print(f"\nQuestion: {result['question']}")
        print(f"Answer: {result['answer']}")

        if result.get("intermediate_steps"):
            print("\n--- Intermediate Steps ---")
            for step in result["intermediate_steps"]:
                print(f"  {step}")

        if result.get("error"):
            print(f"\nError: {result['error']}")
            sys.exit(1)

        sys.exit(0)

    if args.interactive:
        interactive_retrieval()
        sys.exit(0)

    # No action specified
    parser.print_help()
    print("\nExamples:")
    print("  Construct knowledge graph:")
    print("    python main.py --construct --pdf data/source/atrial_fibrillation.pdf")
    print("\n  Construct using existing extractions:")
    print("    python main.py --construct --pdf data/source/atrial_fibrillation.pdf --use-existing --extraction-dir data/extracted")
    print("\n  Query the knowledge graph:")
    print('    python main.py --query "What are the symptoms of atrial fibrillation?"')
    print("\n  Interactive query mode:")
    print("    python main.py --interactive")
    print("\n  Show graph statistics:")
    print("    python main.py --stats")
    print("\n  Validate configuration:")
    print("    python main.py --validate-config")


if __name__ == "__main__":
    main()
