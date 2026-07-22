from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Literal
from backend.services.groq_service import get_chat_response, generate_chat_title

router = APIRouter()


class ChatMessage(BaseModel):
    """Message in the conversation history."""
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    """Incoming chat request from frontend."""
    message: str
    # Per-chat conversation history from the active chat session (frontend localStorage).
    # This is sent with every request so Orion remembers prior messages in THIS chat only.
    history: Optional[List[ChatMessage]] = None


class ChatTitleRequest(BaseModel):
    """Request to generate an auto-title for a new chat."""
    message: str


@router.post("/chat")
async def chat(data: ChatRequest):
    """
    Main chat endpoint. Accepts message + per-chat history.
    Returns response and (optionally) auto-generated title for new chats.
    """
    try:
        # Convert history to list of dicts if provided
        history_list = []
        if data.history:
            history_list = [{"role": h.role, "content": h.content} for h in data.history]

        # Get response from Groq service (with history context)
        response_text, updated_history = get_chat_response(
            data.message,
            history_list
        )

        return {
            "response": response_text,
            # Return updated history so frontend can store it in the chat session
            # (This closes the loop: frontend sends history → backend uses it → returns updated history)
            "history": updated_history
        }

    except Exception as e:
        print("CHAT ERROR:", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/generate-title")
async def generate_title(data: ChatTitleRequest):
    """
    Generate an auto-title for a new chat based on the first message.
    Called by frontend when creating a new chat to label it smartly.
    """
    try:
        title = generate_chat_title(data.message)
        return {
            "title": title
        }
    except Exception as e:
        print("TITLE GENERATION ERROR:", e)
        # Fallback: use first N chars of message
        fallback_title = (data.message[:40] + "...") if len(data.message) > 40 else data.message
        return {
            "title": fallback_title
        }