"""
Chat Database Operations - Save conversations to MongoDB
File location: backend/chat_db.py

CHANGES (backend architecture fix):
- Every place that turned chat_id into an ObjectId now goes through
  `_to_query_id`, which safely falls back to a plain string _id. This is
  what lets a chat be lazily created (see `ensure_chat`) using whatever id
  the frontend is already using, without forcing a frontend rewrite to
  switch id schemes.
- `save_message` now accepts and stores `model` (which AI model produced
  an assistant message) — required by the target schema.
- New `ensure_chat`: if `/chat/send` is called with a chat_id that has no
  parent chat document yet, this creates one instead of silently orphaning
  the message (previous behavior).
"""

from datetime import datetime
from typing import List, Optional, Dict
from bson import ObjectId
from bson.errors import InvalidId
from backend.mongodb_config import get_chats_collection, get_messages_collection


def _to_query_id(chat_id: str):
    """Use a real ObjectId when possible, otherwise fall back to the raw
    string so client-generated ids don't crash Mongo lookups."""
    if chat_id and ObjectId.is_valid(chat_id):
        return ObjectId(chat_id)
    return chat_id


class ChatDB:
    """Database operations for chats"""

    @staticmethod
    def create_chat(user_email: str, title: str = "New Chat") -> Optional[Dict]:
        try:
            chats = get_chats_collection()
            if chats is None:
                return None

            chat_data = {
                "user_email": user_email,
                "title": title,
                "created_at": datetime.now(),
                "updated_at": datetime.now(),
                "message_count": 0,
                "deleted": False,
            }
            result = chats.insert_one(chat_data)
            chat_data["_id"] = str(result.inserted_id)
            return chat_data
        except Exception as e:
            print(f"Error creating chat: {e}")
            return None

    @staticmethod
    def ensure_chat(chat_id: str, user_email: Optional[str] = None, title: str = "New Chat") -> None:
        """
        Lazily create a parent chat document if one doesn't exist yet.
        Used by /chat/send so that a client-generated chat_id (from a
        session that never explicitly called POST /chat/create) still ends
        up with a real, listable chat instead of orphaned messages.
        Safe to call every time — it's a no-op if the chat already exists.
        """
        try:
            chats = get_chats_collection()
            if chats is None or not chat_id:
                return

            query_id = _to_query_id(chat_id)
            existing = chats.find_one({"_id": query_id})
            if existing:
                return

            chats.insert_one({
                "_id": query_id,
                "user_email": user_email or "unknown",
                "title": title,
                "created_at": datetime.now(),
                "updated_at": datetime.now(),
                "message_count": 0,
                "deleted": False,
            })
        except Exception as e:
            print(f"Error ensuring chat: {e}")

    @staticmethod
    def get_chat(chat_id: str) -> Optional[Dict]:
        try:
            chats = get_chats_collection()
            if chats is None:
                return None
            chat = chats.find_one({"_id": _to_query_id(chat_id), "deleted": False})
            if chat:
                chat["_id"] = str(chat["_id"])
                chat["created_at"] = chat["created_at"].isoformat()
                chat["updated_at"] = chat["updated_at"].isoformat()
            return chat
        except (InvalidId, Exception) as e:
            print(f"Error getting chat: {e}")
            return None

    @staticmethod
    def get_user_chats(user_email: str) -> List[Dict]:
        try:
            chats = get_chats_collection()
            if chats is None:
                return []
            user_chats = list(chats.find({"user_email": user_email, "deleted": False}).sort("updated_at", -1))
            for chat in user_chats:
                chat["_id"] = str(chat["_id"])
                chat["created_at"] = chat["created_at"].isoformat()
                chat["updated_at"] = chat["updated_at"].isoformat()
            return user_chats
        except Exception as e:
            print(f"Error getting user chats: {e}")
            return []

    @staticmethod
    def update_chat_title(chat_id: str, title: str) -> bool:
        try:
            chats = get_chats_collection()
            if chats is None:
                return False
            result = chats.update_one(
                {"_id": _to_query_id(chat_id)},
                {"$set": {"title": title, "updated_at": datetime.now()}}
            )
            return result.modified_count > 0
        except Exception as e:
            print(f"Error updating chat title: {e}")
            return False

    @staticmethod
    def delete_chat(chat_id: str) -> bool:
        try:
            chats = get_chats_collection()
            if chats is None:
                return False
            result = chats.update_one(
                {"_id": _to_query_id(chat_id)},
                {"$set": {"deleted": True, "updated_at": datetime.now()}}
            )
            return result.modified_count > 0
        except Exception as e:
            print(f"Error deleting chat: {e}")
            return False

    @staticmethod
    def save_message(
        chat_id: str,
        role: str,
        content: str,
        image_url: Optional[str] = None,
        pdf_url: Optional[str] = None,
        model: Optional[str] = None,
    ) -> Optional[Dict]:
        """
        model: which AI model produced this message. Only meaningful for
        role="assistant" — pass None for user messages.
        """
        try:
            messages = get_messages_collection()
            if messages is None:
                return None

            message_data = {
                "chat_id": chat_id,
                "role": role,
                "content": content,
                "image_url": image_url,
                "pdf_url": pdf_url,
                "model": model,
                "created_at": datetime.now(),
                "edited": False,
                "edited_at": None,
            }
            result = messages.insert_one(message_data)

            # Update parent chat document (id-scheme safe)
            chats = get_chats_collection()
            if chats is not None:
                chats.update_one(
                    {"_id": _to_query_id(chat_id)},
                    {
                        "$inc": {"message_count": 1},
                        "$set": {"updated_at": datetime.now(), "last_message": content[:100]},
                    }
                )

            message_data["_id"] = str(result.inserted_id)
            message_data["created_at"] = message_data["created_at"].isoformat()
            return message_data
        except Exception as e:
            print(f"Error saving message: {e}")
            return None

    @staticmethod
    def get_chat_messages(chat_id: str, limit: int = 100) -> List[Dict]:
        try:
            messages = get_messages_collection()
            if messages is None:
                return []
            chat_messages = list(messages.find({"chat_id": chat_id}).sort("created_at", 1).limit(limit))
            for msg in chat_messages:
                msg["_id"] = str(msg["_id"])
                msg["created_at"] = msg["created_at"].isoformat()
                if msg.get("edited_at"):
                    msg["edited_at"] = msg["edited_at"].isoformat()
            return chat_messages
        except Exception as e:
            print(f"Error getting messages: {e}")
            return []

    @staticmethod
    def edit_message(message_id: str, new_content: str) -> bool:
        try:
            messages = get_messages_collection()
            if messages is None:
                return False
            result = messages.update_one(
                {"_id": ObjectId(message_id)},
                {"$set": {"content": new_content, "edited": True, "edited_at": datetime.now()}}
            )
            return result.modified_count > 0
        except Exception as e:
            print(f"Error editing message: {e}")
            return False

    @staticmethod
    def delete_message(message_id: str) -> bool:
        try:
            messages = get_messages_collection()
            if messages is None:
                return False
            result = messages.delete_one({"_id": ObjectId(message_id)})
            return result.deleted_count > 0
        except Exception as e:
            print(f"Error deleting message: {e}")
            return False

    @staticmethod
    def search_chats(user_email: str, query: str) -> List[Dict]:
        try:
            chats = get_chats_collection()
            messages = get_messages_collection()
            if chats is None or messages is None:
                return []

            title_matches = list(chats.find({
                "user_email": user_email,
                "title": {"$regex": query, "$options": "i"},
                "deleted": False
            }))

            message_matches = messages.find({"content": {"$regex": query, "$options": "i"}})
            chat_ids = {msg["chat_id"] for msg in message_matches}

            content_matches = list(chats.find({
                "_id": {"$in": [_to_query_id(cid) for cid in chat_ids]},
                "user_email": user_email,
                "deleted": False
            }))

            all_matches = {chat["_id"]: chat for chat in title_matches + content_matches}
            for chat in all_matches.values():
                chat["_id"] = str(chat["_id"])
                chat["created_at"] = chat["created_at"].isoformat()
                chat["updated_at"] = chat["updated_at"].isoformat()
            return list(all_matches.values())
        except Exception as e:
            print(f"Error searching chats: {e}")
            return []