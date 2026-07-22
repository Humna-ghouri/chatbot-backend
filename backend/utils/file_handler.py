import os
import uuid

UPLOAD_DIR = "uploads"

# folder auto-create
os.makedirs(UPLOAD_DIR, exist_ok=True)


def save_upload_file(file):
    """
    Save UploadFile safely and return file path
    """

    ext = os.path.splitext(file.filename)[1]

    # safe unique filename
    filename = f"{uuid.uuid4()}{ext}"
    file_path = os.path.join(UPLOAD_DIR, filename)

    # write file
    with open(file_path, "wb") as f:
        f.write(file.file.read())

    return file_path


def delete_file(file_path: str):
    """
    Safely delete file
    """

    if file_path and os.path.exists(file_path):
        os.remove(file_path)