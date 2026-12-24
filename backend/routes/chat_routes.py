"""
Chat Routes - Fixed and Working
Handles message sending, chat creation, title generation,
and edit-and-resend / regenerate.
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Query
from typing import List, Optional
from pydantic import BaseModel
from backend.services.groq_service import get_chat_response, generate_chat_title, AVAILABLE_MODELS
from backend.services.image_service import analyze_image
from backend.services.pdf_service import ask_pdf
from backend.chat_db import ChatDB
from backend.services.cloudinary_service import CloudinaryService
import os
import tempfile

router = APIRouter(prefix="/chat", tags=["chat"])


# ==================== Models ====================

class ChatMessage(BaseModel):
    """Message in conversation history"""
    role: str
    content: str


class ChatRequest(BaseModel):
    """Chat request"""
    message: str
    chat_id: str
    history: Optional[List[ChatMessage]] = None
    model: Optional[str] = None
    user_email: Optional[str] = None


class ResendRequest(BaseModel):
    """Edit a user message and/or regenerate the AI reply after it."""
    chat_id: str
    message: str                              # text jis par AI ko jawab dena hai
    message_id: Optional[str] = None          # edit hone wala user message (DB _id)
    edited_content: Optional[str] = None      # naya text (sirf edit par)
    delete_ids: List[str] = []                # jo purane messages hatane hain
    history: Optional[List[ChatMessage]] = None
    model: Optional[str] = None


class ChatTitleRequest(BaseModel):
    """Generate title request"""
    message: str


class CreateChatRequest(BaseModel):
    """Create new chat"""
    title: Optional[str] = "New Chat"


# ==================== Models list (for frontend selector) ====================

@router.get("/models")
async def list_models():
    """Return the models the frontend can let the user pick from."""
    return {
        "success": True,
        "models": [
            {"key": key, "label": val["label"]}
            for key, val in AVAILABLE_MODELS.items()
        ],
    }


# ==================== Main Messaging Endpoints ====================
# NOTE: POST routes (/send, /resend, ...) ko GET "/{chat_id}" se UPAR rakha hai
# taake path conflict na ho.

@router.post("/send")
async def send_message(data: ChatRequest):
    """
    Main endpoint: Send message and get AI response.
    Saves both user and AI messages to MongoDB.
    """
    try:
        if not data.chat_id:
            raise HTTPException(status_code=400, detail="chat_id is required")

        # chat sirf pehli message par actually create hoti hai
        ChatDB.ensure_chat(data.chat_id, data.user_email)

        user_msg = ChatDB.save_message(
            chat_id=data.chat_id, role="user", content=data.message
        )
        if not user_msg:
            raise HTTPException(status_code=500, detail="Failed to save user message")

        history_list = []
        if data.history:
            history_list = [{"role": h.role, "content": h.content} for h in data.history]

        response_text, updated_history = get_chat_response(
            data.message, history_list, model_key=data.model
        )

        ai_msg = ChatDB.save_message(
            chat_id=data.chat_id, role="assistant", content=response_text
        )
        if not ai_msg:
            raise HTTPException(status_code=500, detail="Failed to save AI response")

        return {
            "success": True,
            "user_message": user_msg,
            "ai_message": ai_msg,
            "response": response_text,
            "history": updated_history,
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Send message error: {e}")
        import traceback

        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/resend")
async def resend_message(data: ResendRequest):
    """
    Edit-and-resend / regenerate.
    Pehle AI reply banata hai (fail ho jaye to DB bilkul untouched rehti hai),
    phir message edit, purane messages delete, aur naya AI reply save karta hai.
    """
    try:
        if not data.chat_id:
            raise HTTPException(status_code=400, detail="chat_id is required")
        if not data.message or not data.message.strip():
            raise HTTPException(status_code=400, detail="message cannot be empty")

        history_list = []
        if data.history:
            history_list = [{"role": h.role, "content": h.content} for h in data.history]

        # 1) naya reply generate
        response_text, updated_history = get_chat_response(
            data.message, history_list, model_key=data.model
        )

        # 2) user message edit (agar edit hua hai)
        if data.message_id and data.edited_content:
            try:
                ChatDB.edit_message(data.message_id, data.edited_content)
            except Exception as e:
                print(f"⚠️ edit_message failed for {data.message_id}: {e}")

        # 3) purane messages hatao (edit ke baad wale / purana AI reply)
        for mid in data.delete_ids:
            try:
                ChatDB.delete_message(mid)
            except Exception as e:
                print(f"⚠️ delete_message failed for {mid}: {e}")

        # 4) naya AI reply save
        ai_msg = ChatDB.save_message(
            chat_id=data.chat_id, role="assistant", content=response_text
        )
        if not ai_msg:
            raise HTTPException(status_code=500, detail="Failed to save AI response")

        return {
            "success": True,
            "ai_message": ai_msg,
            "response": response_text,
            "history": updated_history,
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Resend error: {e}")
        import traceback

        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Old endpoint (for compatibility) ====================

@router.post("")
async def chat_legacy(data: ChatRequest):
    """Legacy endpoint - redirects to /send"""
    return await send_message(data)


# ==================== Chat Management ====================

@router.post("/create")
async def create_chat(data: CreateChatRequest, user_email: str = Query(...)):
    """Create new chat session"""
    try:
        chat = ChatDB.create_chat(user_email, data.title)
        if not chat:
            raise HTTPException(status_code=500, detail="Failed to create chat")

        return {
            "success": True,
            "chat": chat,
        }
    except Exception as e:
        print(f"Create chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list")
async def list_chats(user_email: str = Query(...)):
    """Get all chats for user"""
    try:
        chats = ChatDB.get_user_chats(user_email)
        return {
            "success": True,
            "chats": chats,
        }
    except Exception as e:
        print(f"List chats error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Search (must be above "/{chat_id}") ====================

@router.get("/search")
async def search_chats(user_email: str = Query(...), q: str = Query(...)):
    """Search chats by title or content"""
    try:
        results = ChatDB.search_chats(user_email, q)
        return {"success": True, "results": results}
    except Exception as e:
        print(f"Search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{chat_id}")
async def get_chat(chat_id: str):
    """Get single chat with messages"""
    try:
        chat = ChatDB.get_chat(chat_id)
        if not chat:
            raise HTTPException(status_code=404, detail="Chat not found")

        messages = ChatDB.get_chat_messages(chat_id)

        return {
            "success": True,
            "chat": chat,
            "messages": messages,
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Get chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{chat_id}/title")
async def update_chat_title(chat_id: str, title: str = Query(...)):
    """Update chat title"""
    try:
        success = ChatDB.update_chat_title(chat_id, title)
        if not success:
            raise HTTPException(status_code=404, detail="Chat not found")

        return {"success": True, "message": "Chat title updated"}
    except HTTPException:
        raise
    except Exception as e:
        print(f"Update title error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{chat_id}")
async def delete_chat(chat_id: str):
    """Delete chat"""
    try:
        success = ChatDB.delete_chat(chat_id)
        if not success:
            raise HTTPException(status_code=404, detail="Chat not found")

        return {"success": True, "message": "Chat deleted"}
    except HTTPException:
        raise
    except Exception as e:
        print(f"Delete chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Image Support ====================

@router.post("/send-with-image")
async def send_message_with_image(
    chat_id: str = Query(...),
    message: str = Query(...),
    file: UploadFile = File(...),
):
    """
    Send an image + a required caption/question.
    The image is actually analyzed by a vision model.
    """
    tmp_path = None
    try:
        if not chat_id:
            raise HTTPException(status_code=400, detail="chat_id is required")

        if not message or not message.strip():
            raise HTTPException(
                status_code=400,
                detail="Please add a message describing what you want to know about the image.",
            )

        suffix = os.path.splitext(file.filename or "")[1] or ".jpg"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        # Upload to Cloudinary for persistence/preview
        upload_result = CloudinaryService.upload_image(tmp_path)
        image_url = upload_result.get("url") if upload_result.get("success") else None

        # Actually analyze the image with the vision model
        analysis = analyze_image(tmp_path, message)
        if not analysis.get("success"):
            raise HTTPException(
                status_code=500,
                detail=f"Failed to analyze image: {analysis.get('error', 'unknown error')}",
            )
        response_text = analysis["answer"]

        user_msg = ChatDB.save_message(
            chat_id=chat_id, role="user", content=message, image_url=image_url
        )
        ai_msg = ChatDB.save_message(
            chat_id=chat_id, role="assistant", content=response_text
        )

        return {
            "success": True,
            "user_message": user_msg,
            "ai_message": ai_msg,
            "image_url": image_url,
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Send with image error: {e}")
        import traceback

        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


# ==================== PDF Support ====================

@router.post("/send-with-pdf")
async def send_message_with_pdf(
    chat_id: str = Query(...),
    message: str = Query(...),
    file: UploadFile = File(...),
):
    """
    Send a PDF + a required question about it.
    The PDF text is extracted and answered from.
    """
    tmp_path = None
    try:
        if not chat_id:
            raise HTTPException(status_code=400, detail="chat_id is required")

        if not message or not message.strip():
            raise HTTPException(
                status_code=400,
                detail="Please add a question about the PDF.",
            )

        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        upload_result = CloudinaryService.upload_pdf(tmp_path)
        pdf_url = upload_result.get("url") if upload_result.get("success") else None

        response_text = ask_pdf(tmp_path, message)

        user_msg = ChatDB.save_message(
            chat_id=chat_id, role="user", content=message, pdf_url=pdf_url
        )
        ai_msg = ChatDB.save_message(
            chat_id=chat_id, role="assistant", content=response_text
        )

        return {
            "success": True,
            "user_message": user_msg,
            "ai_message": ai_msg,
            "pdf_url": pdf_url,
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Send with PDF error: {e}")
        import traceback

        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


# ==================== Edit & Delete single message ====================

@router.put("/message/{message_id}")
async def edit_message(message_id: str, content: str = Query(...)):
    """Edit message"""
    try:
        success = ChatDB.edit_message(message_id, content)
        if not success:
            raise HTTPException(status_code=404, detail="Message not found")

        return {"success": True, "message": "Message updated"}
    except HTTPException:
        raise
    except Exception as e:
        print(f"Edit message error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/message/{message_id}")
async def delete_message(message_id: str):
    """Delete message"""
    try:
        success = ChatDB.delete_message(message_id)
        if not success:
            raise HTTPException(status_code=404, detail="Message not found")

        return {"success": True, "message": "Message deleted"}
    except HTTPException:
        raise
    except Exception as e:
        print(f"Delete message error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Title Generation ====================

@router.post("/generate-title")
async def generate_title(data: ChatTitleRequest):
    """Generate auto-title for chat from first message"""
    try:
        title = generate_chat_title(data.message)
        return {"success": True, "title": title}
    except Exception as e:
        print(f"Generate title error: {e}")
        fallback_title = (data.message[:40] + "...") if len(data.message) > 40 else data.message
        return {"success": True, "title": fallback_title}