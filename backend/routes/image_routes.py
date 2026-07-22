from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional
from backend.services.image_service import analyze_image
from backend.utils.file_handler import save_upload_file, delete_file

router = APIRouter()


@router.post("/analyze-image")
async def analyze_image_api(
    file: UploadFile = File(...),
    prompt: Optional[str] = Form(None),
):

    file_path = None

    try:
        file_path = save_upload_file(file)
        result = analyze_image(file_path, prompt)

        if not result.get("success"):
            raise HTTPException(
                status_code=500,
                detail=result.get("error", "Image analysis failed")
            )

        return {
            "caption": result["caption"],
            "answer": result.get("answer"),
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        if file_path:
            delete_file(file_path)