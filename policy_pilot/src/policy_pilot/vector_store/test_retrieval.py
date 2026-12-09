
from policy_pilot.vector_store.retriever import (
    create_policy_retriever
)


def main():

    # Step 1: Employee context
    employee_country = "Germany"
    employee_role = "employee"

    # Step 2: Employee question
    question = "How many annual leave days are employees entitled to?"

    print("\n========== RETRIEVAL TEST ==========")
    print("Country:", employee_country)
    print("Role:", employee_role)
    print("Question:", question)

    # Step 3: Create metadata-filtered retriever
    retriever = create_policy_retriever(
        country=employee_country,
        role=employee_role,
        top_k=3
    )

    # Step 4: Retrieve relevant policy chunks
    documents = retriever.invoke(question)

    # Step 5: Display retrieved results
    print("\nRetrieved documents:", len(documents))

    for index, document in enumerate(documents, start=1):

        print(f"\n---------- Result {index} ----------")
        print("Content:")
        print(document.page_content)

        print("\nMetadata:")
        print(document.metadata)

    print("\n========== TEST COMPLETED ==========")


if __name__ == "__main__":
    main()
