# import whisper

# # Better than base for accuracy across languages
# model = whisper.load_model("base")


# def speech_to_text(audio_path):
#     try:
#         # No `language` param = Whisper auto-detects the spoken language
#         # (this was previously hardcoded to "ur" which broke English/other speech)
#         result = model.transcribe(
#             audio_path,
#             fp16=False
#         )

#         print("FULL RESULT:")
#         print(result)
#         print("DETECTED LANGUAGE:", result.get("language"))

#         return result["text"]

#     except Exception as e:
#         print("WHISPER ERROR:", str(e))
#         return str(e)
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def speech_to_text(audio_path):
    with open(audio_path, "rb") as f:
        result = client.audio.transcriptions.create(
            file=(os.path.basename(audio_path), f.read()),
            model="whisper-large-v3-turbo",
        )
    return result.text