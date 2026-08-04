# """
# Translation Routes - Simplified (using Groq)
# Same filename, no heavy NLLB model
# """

# from fastapi import APIRouter, Query
# from backend.services.translation_service import translate_text

# router = APIRouter()


# @router.post("/translate")
# def translate(
#     text: str = Query(...),
#     target_language: str = Query(...)
# ):
#     """Translate text using Groq (no heavy model)."""

#     result = translate_text(text, target_language)

#     if not result.get("success"):
#         return {"error": result.get("error")}

#     return {
#         "translated_text": result["translated_text"],
#         "original_text": result["original_text"],
#         "target_language": result["target_language"],
#     }
"""
Translation Routes - Simplified (using Groq)
File location: backend/routes/translate_routes.py
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from backend.services.translation_service import translate_text

router = APIRouter()


class TranslateRequest(BaseModel):
    text: str
    target_language: str
    source_language: Optional[str] = None


@router.post("/translate")
def translate(payload: TranslateRequest):
    """Translate text using Groq (no heavy model)."""

    result = translate_text(
        text=payload.text,
        target_language=payload.target_language,
        source_language=payload.source_language,
    )

    if not result.get("success"):
        return {"error": result.get("error")}

    return {
        "translated_text": result["translated_text"],
        "original_text": result["original_text"],
        "source_language": result["source_language"],
        "target_language": result["target_language"],
    }