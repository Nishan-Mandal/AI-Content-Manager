import io
import uuid
import urllib.parse
from PIL import Image
from app.core.firebase import firebase_client
from app.core.logger import logger

class StorageService:
    """
    Dedicated service for uploading media assets directly to Firebase Cloud Storage
    and generating publicly accessible, permanent CDN download URLs.
    """

    @classmethod
    def upload_image_bytes(
        cls,
        image_bytes: bytes,
        destination_path: str,
        content_type: str = "image/jpeg",
        optimize_quality: int = 90
    ) -> str:
        """
        Uploads raw image bytes to Firebase Storage, sets download token metadata,
        and returns the permanent Firebase Storage media URL.
        """
        bucket = firebase_client.bucket
        if not bucket:
            raise RuntimeError(
                "[StorageService] Firebase Storage bucket is not ready. "
                "Ensure FIREBASE_STORAGE_BUCKET is configured in .env."
            )

        # 1. Optimize image format with Pillow to ensure valid JPEG RGB bytes
        try:
            with Image.open(io.BytesIO(image_bytes)) as img:
                if img.mode in ("RGBA", "P"):
                    img = img.convert("RGB")
                
                output_buffer = io.BytesIO()
                fmt = "JPEG" if "jpeg" in content_type.lower() or "jpg" in content_type.lower() else "WEBP"
                img.save(output_buffer, format=fmt, quality=optimize_quality, optimize=True)
                final_bytes = output_buffer.getvalue()
        except Exception as e:
            logger.warning(f"[StorageService] Pillow optimization skipped: {e}. Uploading raw bytes.")
            final_bytes = image_bytes

        # 2. Upload to Firebase Storage Bucket
        blob = bucket.blob(destination_path)
        
        # 3. Attach a unique download token in metadata (Firebase standard for public tokens)
        download_token = str(uuid.uuid4())
        blob.metadata = {
            "firebaseStorageDownloadTokens": download_token,
            "uploaded_by": "needmet_image_agent"
        }

        blob.upload_from_string(final_bytes, content_type=content_type)
        
        # Safe attempt at make_public (passes gracefully under Uniform Bucket-Level Access)
        try:
            blob.make_public()
        except Exception:
            pass

        # 4. Construct the standard Firebase Storage CDN download URL
        encoded_path = urllib.parse.quote(blob.name, safe="")
        bucket_name = bucket.name
        public_url = (
            f"https://firebasestorage.googleapis.com/v0/b/{bucket_name}/o/{encoded_path}"
            f"?alt=media&token={download_token}"
        )

        logger.info(f"[StorageService] Uploaded {len(final_bytes)} bytes to {destination_path} -> {public_url}")
        return public_url
