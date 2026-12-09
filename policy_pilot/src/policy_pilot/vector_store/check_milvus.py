
from pymilvus import MilvusClient

client = MilvusClient(
    uri="C:/Users/Acer/Desktop/PolicyPilot-v2/policy_pilot/data/milvus_policies.db"
)

try:
    client.load_collection(
        collection_name="hr_policies"
    )

    results = client.query(
        collection_name="hr_policies",
        filter='country == "GERMANY"',
        output_fields=[
            "chunk_id",
            "document_id",
            "country",
            "version",
            "effective_date",
            "audience",
            "status",
            "source"
        ],
        limit=100
    )

    print("\n========== GERMANY POLICIES ==========")

    print("Total chunks:", len(results))

    document_ids = set()

    for item in results:
        document_ids.add(item["document_id"])
        print(item)

    print("\nUnique documents:", len(document_ids))

    for doc_id in document_ids:
        print("Document ID:", doc_id)

    print("\n======================================")

finally:
    client.close()
