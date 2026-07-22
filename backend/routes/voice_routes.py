from fastapi import APIRouter, UploadFile, File, HTTPException
from backend.services.voice_service import speech_to_text
from backend.utils.file_handler import save_upload_file, delete_file
import subprocess
import os

router = APIRouter()


@router.post("/voice")
async def voice_api(file: UploadFile = File(...)):

    file_path = None
    wav_path = None

    try:
        # 1. Save uploaded file
        file_path = save_upload_file(file)

        print("=" * 50)
        print("ORIGINAL FILE:", file_path)

        # 2. Convert WEBM → WAV
        wav_path = file_path + ".wav"

        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                file_path,
                "-ar",
                "16000",
                "-ac",
                "1",
                wav_path,
            ],
            check=True,
            capture_output=True,
            text=True,
        )

        print("WAV FILE:", wav_path)

        if os.path.exists(wav_path):
            print("WAV SIZE:", os.path.getsize(wav_path), "bytes")
        else:
            print("WAV FILE NOT CREATED")

        # 3. Speech to text
        text = speech_to_text(wav_path)

        print("TRANSCRIBED:", text)
        print("=" * 50)

        return {
            "response": text if text else "No speech detected"
        }

    except subprocess.CalledProcessError as e:
        print("FFMPEG ERROR:", e.stderr)
        raise HTTPException(
            status_code=500,
            detail=f"FFmpeg Error: {e.stderr}"
        )

    except Exception as e:
        print("VOICE API ERROR:", str(e))
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:
        # Cleanup files
        if file_path and os.path.exists(file_path):
            delete_file(file_path)

        if wav_path and os.path.exists(wav_path):
            os.remove(wav_path)