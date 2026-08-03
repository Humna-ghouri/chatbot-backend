"""
MongoDB connection setup (sync, pymongo).
File location: backend/mongodb_config.py
"""

import os
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError

load_dotenv()

MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017/orion_ai")

db = None

try:
    client = MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")  # force a real connection check
    db = client.get_database()   # uses the db name from the URL (e.g. orion_ai)
    print(f"✅ MongoDB connected successfully! Using database: {db.name}")
except ServerSelectionTimeoutError:
    print("❌ Could not connect to MongoDB. Check your MONGO_URL in .env")
except Exception as e:
    print(f"❌ MongoDB connection error: {e}")


def get_users_collection():
    return db["users"] if db is not None else None


def get_chats_collection():
    return db["chats"] if db is not None else None


def get_messages_collection():
    return db["messages"] if db is not None else None


def create_indexes():
    """Call once on startup to speed up queries."""
    if db is None:
        return
    try:
        db["users"].create_index("email", unique=True)
        db["chats"].create_index("user_email")
        db["messages"].create_index("chat_id")
        print("✅ Database indexes created")
    except Exception as e:
        print(f"⚠️  Index creation warning: {e}")