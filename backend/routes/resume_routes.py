"""
Resume Routes - Simplified (using Groq)
Same filename, lighter implementation
"""

from fastapi import APIRouter, UploadFile, File, HTTPException
from backend.services.resume_service import extract_text, analyze_resume
from backend.utils.file_handler import save_upload_file, delete_file

router = APIRouter()


@router.post("/analyze-resume")
async def analyze_resume_api(file: UploadFile = File(...)):
    """Analyze resume using Groq."""
    file_path = None

    try:
        file_path = save_upload_file(file)

        text = extract_text(file_path)

        result = analyze_resume(text)

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        if file_path:
            delete_file(file_path)