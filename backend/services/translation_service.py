from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

# Model load (one time)
model_name = "facebook/nllb-200-distilled-600M"

tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForSeq2SeqLM.from_pretrained(model_name)


# Language mapping (clean & reusable)
LANG_MAP = {
    "en": "eng_Latn",
    "ur": "urd_Arab",
    "hi": "hin_Deva",
    "fr": "fra_Latn",
    "es": "spa_Latn",
    "de": "deu_Latn"
}


def translate_text(text: str, src_lang: str, tgt_lang: str):

    try:
        if not text:
            return {"error": "Text is empty"}

        # map languages
        src = LANG_MAP.get(src_lang, src_lang)
        tgt = LANG_MAP.get(tgt_lang, tgt_lang)

        # set source language
        tokenizer.src_lang = src

        # tokenize input
        inputs = tokenizer(text, return_tensors="pt")

        # generate translation
        translated_tokens = model.generate(
            **inputs,
            forced_bos_token_id=tokenizer.convert_tokens_to_ids(tgt)
        )

        # decode output
        output = tokenizer.batch_decode(
            translated_tokens,
            skip_special_tokens=True
        )[0]

        return {
            "original_text": text,
            "translated_text": output,
            "source_language": src,
            "target_language": tgt
        }

    except Exception as e:
        return {
            "error": str(e)
        }