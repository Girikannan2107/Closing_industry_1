from pymongo import MongoClient
from dotenv import load_dotenv
import os

load_dotenv()

mongo_uri = os.getenv("MONGO_URL")
db_name = os.getenv("MONGO_DB_NAME")

if not mongo_uri:
    raise ValueError("MONGO_URL not found in .env")

if not db_name:
    raise ValueError("MONGO_DB_NAME not found in .env")

try:
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)

    # Test connection
    client.admin.command("ping")
    print("✅ Connected to MongoDB")

    # Get/create database
    db = client[db_name]

    # MongoDB creates the DB only after data is written
    db.init_collection.insert_one({"status": "initialized"})

    print(f"✅ Database '{db_name}' created/verified")

    print("\nAvailable databases:")
    for db_name in client.list_database_names():
        print(f" - {db_name}")

except Exception as e:
    print(f"❌ Error: {e}")