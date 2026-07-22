import whisper

# Better than base for accuracy across languages
model = whisper.load_model("base")


def speech_to_text(audio_path):
    try:
        # No `language` param = Whisper auto-detects the spoken language
        # (this was previously hardcoded to "ur" which broke English/other speech)
        result = model.transcribe(
            audio_path,
            fp16=False
        )

        print("FULL RESULT:")
        print(result)
        print("DETECTED LANGUAGE:", result.get("language"))

        return result["text"]

    except Exception as e:
        print("WHISPER ERROR:", str(e))
        return str(e)