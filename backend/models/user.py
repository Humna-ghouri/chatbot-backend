from datetime import datetime
from typing import Optional
 
class User:
    def __init__(self):
        self.id: str
        self.full_name: str
        self.email: str
        self.password_hash: str  # Use bcrypt.hashpw()
        self.is_verified: bool = False
        self.verification_token: Optional[str] = None
        self.verification_expires: Optional[datetime] = None
        self.created_at: datetime = datetime.now()
        self.last_login: Optional[datetime] = None
