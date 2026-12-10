"""Inspect MongoDB collection contents and Atlas Vector Search indexes."""

from pymongo import MongoClient

import config


def main() -> None:
    """Print a basic collection and vector index diagnostic report."""
    config.validate_config()
    client = MongoClient(config.MONGODB_URI, serverSelectionTimeoutMS=10000)
    try:
        client.admin.command("ping")
        collection = client[config.DB_NAME][config.COLLECTION_NAME]

        print("\n=== MongoDB Collection Check ===")
        print("Database:", config.DB_NAME)
        print("Collection:", config.COLLECTION_NAME)
        print("Total stored documents:", collection.count_documents({}))

        document = collection.find_one()
        if document:
            print("\n=== First Stored Document ===")
            print("Fields:", list(document.keys()))
            print("Metadata:", document.get("metadata"))
            embedding = document.get("embedding")
            if embedding:
                print("Embedding dimensions:", len(embedding))
            else:
                print("Embedding field not found!")
        else:
            print("\nCollection is empty!")

        print("\n=== Duplicate Text Values ===")
        pipeline = [
            {"$group": {"_id": "$text", "count": {"$sum": 1}}},
            {"$match": {"count": {"$gt": 1}}},
        ]
        for item in collection.aggregate(pipeline):
            print(item)

        print("\n=== Atlas Search Indexes ===")
        try:
            for index in collection.list_search_indexes():
                print(index)
        except Exception as exc:
            print("Could not retrieve search indexes:", exc)
    finally:
        client.close()


if __name__ == "__main__":
    main()
