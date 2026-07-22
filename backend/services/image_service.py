import os
import base64
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Real vision model — actually "sees" the image, unlike BLIP captioning
# which only produced a generic one-line caption that the old code then
# guessed around. This fixes the "weird/wrong answers" issue.
VISION_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"


def _encode_image_b64(image_path: str) -> str:
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def _guess_mime(image_path: str) -> str:
    ext = image_path.lower().rsplit(".", 1)[-1]
    return {
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "webp": "image/webp",
        "gif": "image/gif",
    }.get(ext, "image/jpeg")


def analyze_image(image_path: str, prompt: str = None):
    """
    Sends the actual image (base64) to a Groq vision model so the model
    really analyzes pixels/content, instead of relying on a separate
    captioning model + guesswork.
    """
    try:
        b64_image = _encode_image_b64(image_path)
        mime = _guess_mime(image_path)

        question = prompt.strip() if prompt and prompt.strip() else (
            "Describe this image in detail: what's in it, any text visible, "
            "colors, layout, and anything notable."
        )

        response = client.chat.completions.create(
            model=VISION_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": question},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime};base64,{b64_image}"},
                        },
                    ],
                }
            ],
            temperature=0.4,
            max_completion_tokens=1024,
        )

        answer = response.choices[0].message.content

        return {
            "success": True,
            "caption": answer,   # kept for backward-compat with old field name
            "answer": answer,
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
        }