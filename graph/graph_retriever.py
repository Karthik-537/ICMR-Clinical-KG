"""Graph retriever for natural language question answering over the knowledge graph."""

import logging
from typing import Optional, Dict, Any

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_neo4j import GraphCypherQAChain, Neo4jGraph
from .prompts import cypher_prompt, CYPHER_EXAMPLES

from config.settings import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class GraphRetriever:
    """Retrieve information from knowledge graph using natural language queries."""

    def __init__(
        self,
        neo4j_graph: Optional[Neo4jGraph] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.0,
        top_k: int = 10
    ):
        """
        Initialize graph retriever.

        Args:
            neo4j_graph: Neo4jGraph instance. If None, creates new connection.
            api_key: Google API key. If None, uses settings.
            model: Gemini model name. If None, uses settings.
            temperature: LLM temperature for generation
            top_k: Number of top results to retrieve
        """
        self.api_key = api_key or settings.GOOGLE_API_KEY
        self.model = model or settings.GEMINI_MODEL
        self.temperature = temperature
        self.top_k = top_k

        if not self.api_key:
            raise ValueError("Google API key is required")

        # Initialize Neo4j graph if not provided
        if neo4j_graph is None:
            self.neo4j_graph = Neo4jGraph(
                url=settings.NEO4J_URI,
                username=settings.NEO4J_READONLY_USER,
                password=settings.NEO4J_PASSWORD,
                database=settings.NEO4J_DATABASE
            )
        else:
            self.neo4j_graph = neo4j_graph

        # Initialize Gemini LLM
        self.llm = ChatGoogleGenerativeAI(
            model=self.model,
            temperature=self.temperature,
            api_key=self.api_key
        )
        logger.info(f"Initialized Gemini model: {self.model}")

        # Initialize QA chain
        self.qa_chain: Optional[GraphCypherQAChain] = None
        logger.info("GraphRetriever initialized")

    def initialize_qa_chain(self) -> GraphCypherQAChain:
        """
        Initialize the GraphCypherQAChain.

        Returns:
            GraphCypherQAChain instance
        """
        logger.info("Initializing GraphCypherQAChain")

        self.neo4j_graph.refresh_schema()
        self.qa_chain = GraphCypherQAChain.from_llm(
            llm=self.llm,
            graph=self.neo4j_graph,
            cypher_prompt=cypher_prompt,
            verbose=True,
            allow_dangerous_requests=True,
            return_intermediate_steps=True,
            top_k=self.top_k
        )

        logger.info("GraphCypherQAChain initialized successfully")
        return self.qa_chain

    def query(
        self,
        question: str,
        return_intermediate_steps: bool = True
    ) -> Dict[str, Any]:
        """
        Query the knowledge graph with a natural language question.

        Workflow:
        1. Receive user question
        2. Generate Cypher using Gemini
        3. Execute Cypher in Neo4j
        4. Retrieve relevant graph context
        5. Generate answer grounded in retrieved information
        6. Return answer and intermediate steps

        Args:
            question: Natural language question
            return_intermediate_steps: Whether to return intermediate steps

        Returns:
            Dictionary with answer and metadata
        """
        if self.qa_chain is None:
            self.initialize_qa_chain()

        # from pathlib import Path
        # schema_path = Path("neo4j_schema.txt")
        # schema_path.parent.mkdir(parents=True, exist_ok=True)
        # schema_path.write_text(
        #     self.neo4j_graph.get_schema,
        #     encoding="utf-8"
        # )

        logger.info(f"Processing query: {question[:100]}...")

        try:
            result = self.qa_chain.invoke(
                {"query": question},
                config={"return_intermediate_steps": return_intermediate_steps}
            )

            response = {
                "question": question,
                "answer": result.get("result", ""),
                "intermediate_steps": result.get("intermediate_steps", []) if return_intermediate_steps else []
            }

            logger.info(f"Query processed successfully. Answer length: {len(response['answer'])}")
            return response

        except Exception as e:
            logger.error(f"Error processing query: {e}", exc_info=True)
            return {
                "question": question,
                "answer": f"Error processing query: {str(e)}",
                "intermediate_steps": [],
                "error": str(e)
            }

    def query_with_context(
        self,
        question: str,
        context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Query with additional context provided.

        Args:
            question: Natural language question
            context: Additional context to include in the query

        Returns:
            Dictionary with answer and metadata
        """
        if context:
            enhanced_question = f"Context: {context}\n\nQuestion: {question}"
        else:
            enhanced_question = question

        return self.query(enhanced_question)

    def get_cypher_for_question(self, question: str) -> str:
        """
        Get the Cypher query that would be generated for a question.

        This is useful for debugging and understanding how questions
        are translated to graph queries.

        Args:
            question: Natural language question

        Returns:
            Generated Cypher query string
        """
        if self.qa_chain is None:
            self.initialize_qa_chain()

        try:
            # Get the generated Cypher without executing
            from langchain_neo4j.chains.graph_qa.prompts import CYPHER_GENERATION_PROMPT

            prompt = CYPHER_GENERATION_PROMPT.format(
                schema=self.neo4j_graph.get_schema,
                question=question
            )

            cypher = self.llm.invoke(prompt).content
            logger.info(f"Generated Cypher: {cypher}")

            return cypher

        except Exception as e:
            logger.error(f"Error generating Cypher: {e}", exc_info=True)
            return f"Error: {str(e)}"

    def execute_cypher(self, query: str, params: Optional[Dict] = None) -> list:
        """
        Execute a raw Cypher query directly.

        Args:
            query: Cypher query string
            params: Optional query parameters

        Returns:
            List of result dictionaries
        """
        try:
            logger.debug(f"Executing Cypher: {query[:100]}...")
            result = self.neo4j_graph.query(query, params)
            logger.info(f"Query returned {len(result)} results")
            return result
        except Exception as e:
            logger.error(f"Error executing Cypher: {e}", exc_info=True)
            raise

    def get_graph_schema(self) -> str:
        """
        Get the schema of the knowledge graph.

        Returns:
            Schema string describing nodes and relationships
        """
        try:
            schema = self.neo4j_graph.get_schema
            logger.info("Retrieved graph schema")
            return schema
        except Exception as e:
            logger.error(f"Error getting schema: {e}", exc_info=True)
            return f"Error: {str(e)}"

    def batch_query(
        self,
        questions: list[str],
        return_intermediate_steps: bool = False
    ) -> list[Dict[str, Any]]:
        """
        Process multiple questions in batch.

        Args:
            questions: List of natural language questions
            return_intermediate_steps: Whether to return intermediate steps

        Returns:
            List of query results
        """
        results = []

        for i, question in enumerate(questions, start=1):
            logger.info(f"Processing batch query {i}/{len(questions)}")

            result = self.query(question, return_intermediate_steps)
            results.append(result)

        logger.info(f"Batch query complete. Processed {len(results)} questions")
        return results
