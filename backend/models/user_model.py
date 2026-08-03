"""
User Model and Database Operations
File location: backend/models/user_model.py
"""

from datetime import datetime
from typing import Optional, Dict, Any
import uuid
import bcrypt
from backend.mongodb_config import get_users_collection


class User:
    """User model for MongoDB"""

    def __init__(
        self,
        email: str,
        full_name: str,
        password_hash: str,
        id: Optional[str] = None,
        verified: bool = False,
        created_at: Optional[datetime] = None,
        last_login: Optional[datetime] = None,
    ):
        self.id = id or str(uuid.uuid4())
        self.email = email
        self.full_name = full_name
        self.password_hash = password_hash
        self.verified = verified
        self.created_at = created_at or datetime.now()
        self.last_login = last_login

    def to_dict(self) -> Dict[str, Any]:
        return {
            "_id": self.id,
            "email": self.email,
            "full_name": self.full_name,
            "password_hash": self.password_hash,
            "is_verified": self.verified,
            "created_at": self.created_at,
            "last_login": self.last_login,
        }


    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "User":
        return User(
        id=str(data.get("_id")),
        email=data["email"],
        full_name=data["full_name"],
        password_hash=data["password_hash"],
        verified=data.get("is_verified", False),
        created_at=data.get("created_at"),
        last_login=data.get("last_login"),
    )


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=10)
    return bcrypt.hashpw(password.encode(), salt).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


class UserDB:
    """Database operations for users"""

    @staticmethod
    def create_user(email: str, full_name: str, password: str) -> Optional[User]:
        try:
            users = get_users_collection()
            if users is None:
                return None

            existing = users.find_one({"email": email})
            if existing:
                return None

            password_hash = hash_password(password)
            user = User(
                email=email,
                full_name=full_name,
                password_hash=password_hash,
                verified=False,
            )
            users.insert_one(user.to_dict())
            return user
        except Exception as e:
            print(f"Error creating user: {e}")
            return None

    @staticmethod
    def get_user_by_email(email: str) -> Optional[User]:
        try:
            users = get_users_collection()
            if users is None:
                return None
            user_data = users.find_one({"email": email})
            return User.from_dict(user_data) if user_data else None
        except Exception as e:
            print(f"Error getting user: {e}")
            return None

    @staticmethod
    def get_user_by_id(user_id: str) -> Optional[User]:
        try:
            users = get_users_collection()
            if users is None:
                return None
            user_data = users.find_one({"_id": user_id})
            return User.from_dict(user_data) if user_data else None
        except Exception as e:
            print(f"Error getting user: {e}")
            return None

    @staticmethod
    def verify_user(email: str) -> bool:
        try:
            users = get_users_collection()
            if users is None:
                return False
            result = users.update_one({"email": email}, {"$set": {"is_verified": True}})
            return result.modified_count > 0
        except Exception as e:
            print(f"Error verifying user: {e}")
            return False

    @staticmethod
    def update_password(email: str, new_password: str) -> bool:
        try:
            users = get_users_collection()
            if users is None:
                return False
            password_hash = hash_password(new_password)
            result = users.update_one(
                {"email": email}, {"$set": {"password_hash": password_hash}}
            )
            return result.modified_count > 0
        except Exception as e:
            print(f"Error updating password: {e}")
            return False

    @staticmethod
    def update_last_login(email: str) -> bool:
        try:
            users = get_users_collection()
            if users is None:
                return False
            result = users.update_one(
                {"email": email}, {"$set": {"last_login": datetime.now()}}
            )
            return result.modified_count > 0
        except Exception as e:
            print(f"Error updating last login: {e}")
            return False

    @staticmethod
    def user_exists(email: str) -> bool:
        try:
            users = get_users_collection()
            if users is None:
                return False
            return users.find_one({"email": email}) is not None
        except Exception as e:
            print(f"Error checking user existence: {e}")
            return False
