"""
PDF Routes - Simplified (using Groq)
Same filename, lighter implementation
"""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from backend.services.pdf_service import ask_pdf
from backend.utils.file_handler import save_upload_file, delete_file

router = APIRouter()


@router.post("/pdf-chat")
async def pdf_chat_api(file: UploadFile = File(...), question: str = Form(...)):
    """Ask questions about PDF using Groq."""
    file_path = None

    try:
        file_path = save_upload_file(file)
        answer = ask_pdf(file_path, question)

        return {"response": answer}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        if file_path:
            delete_file(file_path)