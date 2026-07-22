from fastapi import APIRouter
from pydantic import BaseModel
from backend.services.translation_service import translate_text

router = APIRouter()


class TranslateRequest(BaseModel):
    text: str
    src_lang: str
    tgt_lang: str


@router.post("/translate")
def translate(data: TranslateRequest):

    translated = translate_text(
        data.text,
        data.src_lang,
        data.tgt_lang
    )

    return {
        "translated_text": translated
    }