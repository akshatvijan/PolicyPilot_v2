
import json
import traceback

from crewai.tools import tool

from policy_pilot.ingestion.embedder import embed_query
from policy_pilot.vector_store.milvus_store import search_chunks


def create_retrieval_tool(
    employee_country: str,
    employee_role: str
):
    """
    Create a CrewAI retrieval tool for an authenticated employee.

    Employee country and role are fixed when the tool is created.
    """

    @tool(
        "HR Policy Retrieval Tool",
        result_as_answer=True
    )
    def retrieve_policy_clauses(query: str) -> str:
        """
        Retrieve relevant active HR policy clauses.

        Input:
            query: Employee's HR policy question.

        Returns:
            Relevant policy chunks with their source metadata.
        """

        if not query or not query.strip():
            return "Please provide a valid policy question."

        try:
            print("\n========== POLICY RETRIEVAL STARTED ==========")
            print(f"Employee country: {employee_country}")
            print(f"Employee role: {employee_role}")
            print(f"Employee query: {query}")

            # Step 1: Generate query embedding
            query_embedding = embed_query(query)

            print("Query embedding generated successfully.")

            # Step 2: Search Milvus
            results = search_chunks(
                query_embedding=query_embedding,
                employee_country=employee_country,
                employee_role=employee_role,
                limit=5
            )

            print(f"Retrieved chunks: {len(results)}")

            if not results:
                print("No relevant policy evidence found.")

                return (
                    "### Retrieved Policy Evidence\n\n"
                    "No relevant active policy evidence was found "
                    "for this employee's country and role."
                )

            # Step 3: Format retrieved evidence
            retrieved_policies = []

            for hit in results:

                entity = hit.get("entity", {})

                retrieved_policies.append({
                    "similarity_score": hit.get("distance"),
                    "chunk_id": entity.get("chunk_id"),
                    "document_id": entity.get("document_id"),
                    "country": entity.get("country"),
                    "version": entity.get("version"),
                    "effective_date": entity.get("effective_date"),
                    "audience": entity.get("audience"),
                    "source": entity.get("source"),
                    "page_number": entity.get("page_number"),
                    "policy_text": entity.get("text")
                })

            print("Policy evidence formatted successfully.")
            print("========== POLICY RETRIEVAL COMPLETED ==========\n")

            return (
                "### Retrieved Policy Evidence\n\n"
                + json.dumps(
                    retrieved_policies,
                    indent=2,
                    ensure_ascii=False
                )
            )

        except Exception as error:

            print("\n========== POLICY RETRIEVAL ERROR ==========")
            print(f"Error: {error}")

            traceback.print_exc()

            print("========== END OF RETRIEVAL ERROR ==========\n")

            return (
                f"Policy retrieval failed: {str(error)}"
            )

    return retrieve_policy_clauses
