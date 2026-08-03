"""
Cloudinary Service for Image and PDF Storage
Upload files to Cloudinary instead of storing locally
"""

import cloudinary
import cloudinary.uploader
import cloudinary.api
import os
from dotenv import load_dotenv
from typing import Optional, Dict, Any


load_dotenv()

# print("========== CLOUDINARY DEBUG ==========")
# print("Cloud Name :", os.getenv("CLOUDINARY_CLOUD_NAME"))
# print("API Key    :", os.getenv("CLOUDINARY_API_KEY"))
# print("Secret OK? :", bool(os.getenv("CLOUDINARY_API_SECRET")))
# print("======================================")

# Configure Cloudinary
cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET")
)

# print("Configured Cloud:", cloudinary.config().cloud_name)
# print("Configured Key  :", cloudinary.config().api_key)

class CloudinaryService:
    """Handle file uploads to Cloudinary"""
    
    @staticmethod
    def upload_image(file_path: str, folder: str = "orion_ai/images") -> Optional[Dict[str, Any]]:
        """
        Upload image to Cloudinary.
        
        Args:
            file_path: Local file path
            folder: Cloudinary folder (default: orion_ai/images)
        
        Returns:
            Dict with url, public_id, secure_url
        """
        try:
            result = cloudinary.uploader.upload(
                file_path,
                folder=folder,
                resource_type="image",
                quality="auto",
                fetch_format="auto"
            )
            return {
                "success": True,
                "url": result.get("secure_url"),
                "public_id": result.get("public_id"),
                "width": result.get("width"),
                "height": result.get("height"),
            }
        except Exception as e:
            print(f"❌ Image upload error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    @staticmethod
    def upload_pdf(file_path: str, folder: str = "orion_ai/pdfs") -> Optional[Dict[str, Any]]:
        """
        Upload PDF to Cloudinary.
        
        Args:
            file_path: Local file path
            folder: Cloudinary folder (default: orion_ai/pdfs)
        
        Returns:
            Dict with url, public_id, pages
        """
        try:
            result = cloudinary.uploader.upload(
                file_path,
                folder=folder,
                resource_type="raw",
                type="upload"
            )
            return {
                "success": True,
                "url": result.get("secure_url"),
                "public_id": result.get("public_id"),
                "bytes": result.get("bytes"),
            }
        except Exception as e:
            print(f"❌ PDF upload error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    @staticmethod
    def upload_video(file_path: str, folder: str = "orion_ai/videos") -> Optional[Dict[str, Any]]:
        """Upload video to Cloudinary"""
        try:
            result = cloudinary.uploader.upload(
                file_path,
                folder=folder,
                resource_type="video",
                quality="auto"
            )
            return {
                "success": True,
                "url": result.get("secure_url"),
                "public_id": result.get("public_id"),
                "duration": result.get("duration"),
            }
        except Exception as e:
            print(f"❌ Video upload error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    @staticmethod
    def delete_file(public_id: str, resource_type: str = "image") -> bool:
        """
        Delete file from Cloudinary.
        
        Args:
            public_id: Cloudinary public_id
            resource_type: "image", "raw" (for PDF), or "video"
        """
        try:
            cloudinary.uploader.destroy(public_id, resource_type=resource_type)
            return True
        except Exception as e:
            print(f"❌ Delete error: {e}")
            return False
    
    @staticmethod
    def get_file_info(public_id: str, resource_type: str = "image") -> Optional[Dict]:
        """Get file info from Cloudinary"""
        try:
            result = cloudinary.api.resource(public_id, resource_type=resource_type)
            return {
                "success": True,
                "url": result.get("secure_url"),
                "created_at": result.get("created_at"),
                "bytes": result.get("bytes"),
            }
        except Exception as e:
            print(f"❌ Get info error: {e}")
            return {"success": False, "error": str(e)}