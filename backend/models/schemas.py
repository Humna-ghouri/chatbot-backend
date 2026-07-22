from pydantic import BaseModel
from typing import List, Optional, Literal


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str
    # NEW: per-chat conversation history coming from the frontend (scoped to
    # whichever chat session is active in the sidebar). Optional so older
    # calls without it still work.
    history: Optional[List[ChatMessage]] = []