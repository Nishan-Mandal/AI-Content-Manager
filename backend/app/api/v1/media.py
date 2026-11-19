from fastapi import APIRouter, Query, HTTPException, Response
import httpx
import io
from PIL import Image
from app.core.logger import logger

router = APIRouter(prefix="/media", tags=["Media & Image Optimization"])

@router.get("/crop")
async def crop_image_for_instagram(
    url: str = Query(..., description="Original image URL to crop for Instagram aspect ratio")
):
    """
    Dynamically center-crops any image to Instagram's supported aspect ratio range (0.8 to 1.91).
    Used so Meta's Instagram Content Publishing API never rejects an image for aspect ratio issues.
    """
    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            resp = await client.get(url)
            if resp.status_code != 200:
                logger.error(f"[MediaCropper] Failed to fetch source image {url}: HTTP {resp.status_code}")
                raise HTTPException(status_code=400, detail="Failed to fetch source image from URL")

        with Image.open(io.BytesIO(resp.content)) as im:
            if im.mode in ("RGBA", "P"):
                im = im.convert("RGB")
            w, h = im.size
            if not h or not w:
                raise HTTPException(status_code=400, detail="Invalid image dimensions")

            ratio = w / h
            cropped = im

            # Instagram feed post rules: Aspect ratio must be between 0.8 (4:5) and 1.91 (1.91:1)
            if ratio > 1.91:
                # Image is too wide: center-crop excess width
                target_w = int(h * 1.91)
                left = (w - target_w) // 2
                cropped = im.crop((left, 0, left + target_w, h))
                logger.info(f"[MediaCropper] Cropped wide image from {w}x{h} (ratio {ratio:.2f}) to {cropped.size[0]}x{cropped.size[1]} (ratio 1.91)")
            elif ratio < 0.8:
                # Image is too tall: center-crop excess height
                target_h = int(w / 0.8)
                top = (h - target_h) // 2
                cropped = im.crop((0, top, w, top + target_h))
                logger.info(f"[MediaCropper] Cropped tall image from {w}x{h} (ratio {ratio:.2f}) to {cropped.size[0]}x{cropped.size[1]} (ratio 0.8)")

            out_buf = io.BytesIO()
            cropped.save(out_buf, format="JPEG", quality=90)
            return Response(content=out_buf.getvalue(), media_type="image/jpeg")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[MediaCropper] Image crop error for {url}: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing image: {str(e)}")

