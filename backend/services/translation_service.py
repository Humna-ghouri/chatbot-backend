# from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

# # Model load (one time)
# model_name = "facebook/nllb-200-distilled-600M"

# tokenizer = AutoTokenizer.from_pretrained(model_name)
# model = AutoModelForSeq2SeqLM.from_pretrained(model_name)


# # Language mapping (clean & reusable)
# LANG_MAP = {
#     "en": "eng_Latn",
#     "ur": "urd_Arab",
#     "hi": "hin_Deva",
#     "fr": "fra_Latn",
#     "es": "spa_Latn",
#     "de": "deu_Latn"
# }


# def translate_text(text: str, src_lang: str, tgt_lang: str):

#     try:
#         if not text:
#             return {"error": "Text is empty"}

#         # map languages
#         src = LANG_MAP.get(src_lang, src_lang)
#         tgt = LANG_MAP.get(tgt_lang, tgt_lang)

#         # set source language
#         tokenizer.src_lang = src

#         # tokenize input
#         inputs = tokenizer(text, return_tensors="pt")

#         # generate translation
#         translated_tokens = model.generate(
#             **inputs,
#             forced_bos_token_id=tokenizer.convert_tokens_to_ids(tgt)
#         )

#         # decode output
#         output = tokenizer.batch_decode(
#             translated_tokens,
#             skip_special_tokens=True
#         )[0]

#         return {
#             "original_text": text,
#             "translated_text": output,
#             "source_language": src,
#             "target_language": tgt
#         }

#     except Exception as e:
#         return {
#             "error": str(e)
#         }
"""
Translation service using Groq (no heavy local model).
File location: backend/services/translation_service.py

Replaces the old NLLB/transformers/torch-based implementation. That model
alone was ~2.4GB and needed torch + transformers + sentencepiece, which
OOMs on a free-tier Render instance (512MB RAM). Groq's chat models handle
translation well and keep the deploy footprint tiny.
"""

import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = "llama-3.3-70b-versatile"

# Accept short codes from the frontend (Translatepanel.tsx) and map them to
# full names for a clearer prompt. Anything not in this map is passed
# through as-is (so raw language names still work).
LANG_NAMES = {
    "en": "English",
    "ur": "Urdu",
    "hi": "Hindi",
    "fr": "French",
    "es": "Spanish",
    "de": "German",
}


def translate_text(text: str, target_language: str, source_language: str = None) -> dict:
    """
    Translate `text` into `target_language` using Groq.

    target_language / source_language accept either a short code
    (en, ur, hi, fr, es, de) or a plain language name. If source_language
    is omitted, the model auto-detects it.
    """
    try:
        if not text or not text.strip():
            return {"success": False, "error": "Text is empty"}

        if not target_language:
            return {"success": False, "error": "target_language is required"}

        tgt_name = LANG_NAMES.get(target_language, target_language)
        src_name = LANG_NAMES.get(source_language, source_language) if source_language else None

        instruction = (
            f"Translate the following text from {src_name} to {tgt_name}."
            if src_name
            else f"Detect the source language and translate the following text into {tgt_name}."
        )

        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        f"{instruction} Reply with ONLY the translated text — "
                        "no explanations, no quotes, no extra commentary."
                    ),
                },
                {"role": "user", "content": text},
            ],
            temperature=0.2,
            max_tokens=1024,
        )

        translated = response.choices[0].message.content.strip()

        return {
            "success": True,
            "original_text": text,
            "translated_text": translated,
            "source_language": source_language or "auto",
            "target_language": target_language,
        }

    except Exception as e:
        return {"success": False, "error": str(e)}