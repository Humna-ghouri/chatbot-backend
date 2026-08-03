# """
# Chat Routes - Fixed and Working
# Handles message sending, chat creation, and title generation
# """

# from fastapi import APIRouter, HTTPException, UploadFile, File, Query
# from typing import List, Optional
# from pydantic import BaseModel
# from backend.services.groq_service import get_chat_response, generate_chat_title
# from backend.chat_db import ChatDB
# from backend.services.cloudinary_service import CloudinaryService
# import os
# import tempfile

# router = APIRouter(prefix="/chat", tags=["chat"])


# # ==================== Models ====================

# class ChatMessage(BaseModel):
#     """Message in conversation history"""
#     role: str
#     content: str


# class ChatRequest(BaseModel):
#     """Chat request"""
#     message: str
#     chat_id: str
#     history: Optional[List[ChatMessage]] = None


# class ChatTitleRequest(BaseModel):
#     """Generate title request"""
#     message: str


# class CreateChatRequest(BaseModel):
#     """Create new chat"""
#     title: Optional[str] = "New Chat"


# # ==================== Chat Management ====================

# @router.post("/create")
# async def create_chat(data: CreateChatRequest, user_email: str = Query(...)):
#     """Create new chat session"""
#     try:
#         chat = ChatDB.create_chat(user_email, data.title)
#         if not chat:
#             raise HTTPException(status_code=500, detail="Failed to create chat")

#         return {
#             "success": True,
#             "chat": chat,
#         }
#     except Exception as e:
#         print(f"Create chat error: {e}")
#         raise HTTPException(status_code=500, detail=str(e))


# @router.get("/list")
# async def list_chats(user_email: str = Query(...)):
#     """Get all chats for user"""
#     try:
#         chats = ChatDB.get_user_chats(user_email)
#         return {
#             "success": True,
#             "chats": chats,
#         }
#     except Exception as e:
#         print(f"List chats error: {e}")
#         raise HTTPException(status_code=500, detail=str(e))


# @router.get("/{chat_id}")
# async def get_chat(chat_id: str):
#     """Get single chat with messages"""
#     try:
#         chat = ChatDB.get_chat(chat_id)
#         if not chat:
#             raise HTTPException(status_code=404, detail="Chat not found")

#         messages = ChatDB.get_chat_messages(chat_id)

#         return {
#             "success": True,
#             "chat": chat,
#             "messages": messages,
#         }
#     except Exception as e:
#         print(f"Get chat error: {e}")
#         raise HTTPException(status_code=500, detail=str(e))


# @router.put("/{chat_id}/title")
# async def update_chat_title(chat_id: str, title: str = Query(...)):
#     """Update chat title"""
#     try:
#         success = ChatDB.update_chat_title(chat_id, title)
#         if not success:
#             raise HTTPException(status_code=404, detail="Chat not found")

#         return {"success": True, "message": "Chat title updated"}
#     except Exception as e:
#         print(f"Update title error: {e}")
#         raise HTTPException(status_code=500, detail=str(e))


# @router.delete("/{chat_id}")
# async def delete_chat(chat_id: str):
#     """Delete chat"""
#     try:
#         success = ChatDB.delete_chat(chat_id)
#         if not success:
#             raise HTTPException(status_code=404, detail="Chat not found")

#         return {"success": True, "message": "Chat deleted"}
#     except Exception as e:
#         print(f"Delete chat error: {e}")
#         raise HTTPException(status_code=500, detail=str(e))


# # ==================== Main Messaging Endpoint ====================

# @router.post("/send")
# async def send_message(data: ChatRequest):
#     """
#     Main endpoint: Send message and get AI response.
#     Saves both user and AI messages to MongoDB.
#     """
#     try:
#         if not data.chat_id:
#             raise HTTPException(status_code=400, detail="chat_id is required")

#         print(f"📨 Received message: {data.message}")
#         print(f"💾 Chat ID: {data.chat_id}")

#         # Save user message to DB
#         user_msg = ChatDB.save_message(
#             chat_id=data.chat_id, role="user", content=data.message
#         )
#         if not user_msg:
#             raise HTTPException(status_code=500, detail="Failed to save user message")

#         print(f"✅ User message saved: {user_msg['_id']}")

#         # Convert history for Groq
#         history_list = []
#         if data.history:
#             history_list = [{"role": h.role, "content": h.content} for h in data.history]

#         # Get AI response from Groq
#         response_text, updated_history = get_chat_response(
#             data.message, history_list
#         )

#         print(f"🤖 AI response: {response_text[:100]}...")

#         # Save AI response to DB
#         ai_msg = ChatDB.save_message(
#             chat_id=data.chat_id, role="assistant", content=response_text
#         )
#         if not ai_msg:
#             raise HTTPException(status_code=500, detail="Failed to save AI response")

#         print(f"✅ AI message saved: {ai_msg['_id']}")

#         return {
#             "success": True,
#             "user_message": user_msg,
#             "ai_message": ai_msg,
#             "response": response_text,  # For backward compatibility
#             "history": updated_history,
#         }

#     except HTTPException:
#         raise
#     except Exception as e:
#         print(f"❌ Send message error: {e}")
#         import traceback

#         traceback.print_exc()
#         raise HTTPException(status_code=500, detail=str(e))


# # ==================== Old endpoint (for compatibility) ====================

# @router.post("")
# async def chat_legacy(data: ChatRequest):
#     """Legacy endpoint - redirects to /send"""
#     return await send_message(data)


# # ==================== Image Support ====================

# @router.post("/send-with-image")
# async def send_message_with_image(
#     chat_id: str = Query(...), message: str = Query(...), file: UploadFile = File(...)
# ):
#     """Send message with image"""
#     try:
#         if not chat_id:
#             raise HTTPException(status_code=400, detail="chat_id is required")

#         # Upload to Cloudinary
#         with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
#             content = await file.read()
#             tmp.write(content)
#             tmp_path = tmp.name

#         upload_result = CloudinaryService.upload_image(tmp_path)
#         os.unlink(tmp_path)

#         if not upload_result.get("success"):
#             raise HTTPException(status_code=500, detail="Failed to upload image")

#         image_url = upload_result["url"]

#         # Save user message with image
#         user_msg = ChatDB.save_message(
#             chat_id=chat_id, role="user", content=message, image_url=image_url
#         )

#         # Get AI response
#         response_text, _ = get_chat_response(message)

#         # Save AI response
#         ai_msg = ChatDB.save_message(
#             chat_id=chat_id, role="assistant", content=response_text
#         )

#         return {
#             "success": True,
#             "user_message": user_msg,
#             "ai_message": ai_msg,
#             "image_url": image_url,
#         }

#     except Exception as e:
#         print(f"Send with image error: {e}")
#         raise HTTPException(status_code=500, detail=str(e))


# # ==================== PDF Support ====================

# @router.post("/send-with-pdf")
# async def send_message_with_pdf(
#     chat_id: str = Query(...), message: str = Query(...), file: UploadFile = File(...)
# ):
#     """Send message with PDF"""
#     try:
#         if not chat_id:
#             raise HTTPException(status_code=400, detail="chat_id is required")

#         # Upload to Cloudinary
#         with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
#             content = await file.read()
#             tmp.write(content)
#             tmp_path = tmp.name

#         upload_result = CloudinaryService.upload_pdf(tmp_path)
#         os.unlink(tmp_path)

#         if not upload_result.get("success"):
#             raise HTTPException(status_code=500, detail="Failed to upload PDF")

#         pdf_url = upload_result["url"]

#         # Save user message with PDF
#         user_msg = ChatDB.save_message(
#             chat_id=chat_id, role="user", content=message, pdf_url=pdf_url
#         )

#         # Get AI response
#         response_text, _ = get_chat_response(message)

#         # Save AI response
#         ai_msg = ChatDB.save_message(
#             chat_id=chat_id, role="assistant", content=response_text
#         )

#         return {
#             "success": True,
#             "user_message": user_msg,
#             "ai_message": ai_msg,
#             "pdf_url": pdf_url,
#         }

#     except Exception as e:
#         print(f"Send with PDF error: {e}")
#         raise HTTPException(status_code=500, detail=str(e))


# # ==================== Edit & Delete ====================

# @router.put("/message/{message_id}")
# async def edit_message(message_id: str, content: str = Query(...)):
#     """Edit message"""
#     try:
#         success = ChatDB.edit_message(message_id, content)
#         if not success:
#             raise HTTPException(status_code=404, detail="Message not found")

#         return {"success": True, "message": "Message updated"}
#     except Exception as e:
#         print(f"Edit message error: {e}")
#         raise HTTPException(status_code=500, detail=str(e))


# @router.delete("/message/{message_id}")
# async def delete_message(message_id: str):
#     """Delete message"""
#     try:
#         success = ChatDB.delete_message(message_id)
#         if not success:
#             raise HTTPException(status_code=404, detail="Message not found")

#         return {"success": True, "message": "Message deleted"}
#     except Exception as e:
#         print(f"Delete message error: {e}")
#         raise HTTPException(status_code=500, detail=str(e))


# # ==================== Title Generation ====================

# @router.post("/generate-title")
# async def generate_title(data: ChatTitleRequest):
#     """Generate auto-title for chat from first message"""
#     try:
#         title = generate_chat_title(data.message)
#         return {"success": True, "title": title}
#     except Exception as e:
#         print(f"Generate title error: {e}")
#         # Fallback
#         fallback_title = (data.message[:40] + "...") if len(data.message) > 40 else data.message
#         return {"success": True, "title": fallback_title}


# # ==================== Search ====================

# @router.get("/search")
# async def search_chats(user_email: str = Query(...), q: str = Query(...)):
#     """Search chats by title or content"""
#     try:
#         results = ChatDB.search_chats(user_email, q)
#         return {"success": True, "results": results}
#     except Exception as e:
#         print(f"Search error: {e}")
#         raise HTTPException(status_code=500, detail=str(e))
"""
Chat Routes - Fixed and Working
Handles message sending, chat creation, and title generation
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
    except Exception as e:
        print(f"Delete chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== Main Messaging Endpoint ====================

@router.post("/send")
async def send_message(data: ChatRequest):
    """
    Main endpoint: Send message and get AI response.
    Saves both user and AI messages to MongoDB.
    """
    try:
        if not data.chat_id:
            raise HTTPException(status_code=400, detail="chat_id is required")

        print(f"📨 Received message: {data.message} | model={data.model}")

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


# ==================== Old endpoint (for compatibility) ====================

@router.post("")
async def chat_legacy(data: ChatRequest):
    """Legacy endpoint - redirects to /send"""
    return await send_message(data)


# ==================== Image Support ====================

@router.post("/send-with-image")
async def send_message_with_image(
    chat_id: str = Query(...),
    message: str = Query(...),
    file: UploadFile = File(...),
):
    """
    Send an image + a required caption/question.
    The image is actually analyzed by a vision model (previous version
    uploaded to Cloudinary but never looked at the image at all).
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
    The PDF text is now actually extracted and answered from
    (previous version uploaded to Cloudinary but never read the PDF at all).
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


# ==================== Edit & Delete ====================

@router.put("/message/{message_id}")
async def edit_message(message_id: str, content: str = Query(...)):
    """Edit message"""
    try:
        success = ChatDB.edit_message(message_id, content)
        if not success:
            raise HTTPException(status_code=404, detail="Message not found")

        return {"success": True, "message": "Message updated"}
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


# ==================== Search ====================

@router.get("/search")
async def search_chats(user_email: str = Query(...), q: str = Query(...)):
    """Search chats by title or content"""
    try:
        results = ChatDB.search_chats(user_email, q)
        return {"success": True, "results": results}
    except Exception as e:
        print(f"Search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))