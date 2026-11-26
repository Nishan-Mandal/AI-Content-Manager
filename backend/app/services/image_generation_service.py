import asyncio
import os
import uuid
from typing import Optional, Dict, Any, List
from google import genai
from google.genai import types
from google.oauth2 import service_account
from app.config import settings
from app.services.storage_service import StorageService
from app.core.logger import logger

class ImageGenerationService:
    """
    Dedicated generator for crafting AI visuals using Google models on Vertex AI
    (gemini-3.1-flash-lite-image / gemini-2.5-flash-image / Imagen), dynamically
    optimizing prompts for editorial domain quality, and persisting images directly
    to Firebase Cloud Storage.
    """

    _cached_credentials = None
    _cached_credentials_path: Optional[str] = None

    @classmethod
    def _build_stylized_prompt(cls, topic_or_heading: str, domain: str = "general", is_hero: bool = True) -> str:
        """
        Transforms an outline headline or topic query into a concise, high-impact
        editorial visual prompt tailored to the industry domain and composition specs.
        """
        domain_lower = (domain or "general").lower()
        if "tech" in domain_lower:
            domain_context = (
                "sleek modern tech command center, subtle cool-blue and warm amber rim lighting, "
                "clean glass and dark architectural surfaces"
            )
        elif "fintech" in domain_lower:
            domain_context = (
                "sunlit minimalist executive workspace, clean geometric data visuals on a sleek display, "
                "warm natural daylight"
            )
        elif "health" in domain_lower:
            domain_context = (
                "pristine modern clinical or medical research suite, soft warm lighting, "
                "empathetic human-centered atmosphere"
            )
        elif "d2c" in domain_lower or "retail" in domain_lower or "lifestyle" in domain_lower:
            domain_context = (
                "editorial lifestyle tabletop, warm natural morning sunlight, tactile organic textures, "
                "rich earthy tones"
            )
        else:
            domain_context = (
                "authentic real-world environment matching the subject, natural golden-hour or soft studio lighting, "
                "clean uncluttered background"
            )

        composition = (
            "striking wide-angle hero editorial photograph, strong focal subject with dramatic depth and contrast, "
            "shallow depth of field, 50mm f/2.0 lens, crisp focus"
            if is_hero else
            "editorial documentary photograph, crisp photorealistic detail, natural textures, "
            "soft ambient lighting, 50mm lens"
        )

        clean_topic = topic_or_heading.replace("#", "").replace("*", "").strip()
        return (
            f"Eye-catching commercial editorial photograph illustrating: {clean_topic}. "
            f"Setting: {domain_context}. "
            f"Style: {composition}. "
            "No text, letters, words, watermarks, logos, or cartoons."
        )

    @classmethod
    def _get_candidate_models(cls) -> List[str]:
        """Returns ordered list of candidate image models to try (primary -> fallback)."""
        models = [
            getattr(settings, "IMAGEN_MODEL", "gemini-3.1-flash-lite-image"),
            "gemini-3.1-flash-lite-image",
            getattr(settings, "IMAGEN_FALLBACK_MODEL", "gemini-2.5-flash-image"),
            "imagen-3.0-fast-generate-001"
        ]
        seen = set()
        deduped = []
        for m in models:
            if m and m not in seen:
                seen.add(m)
                deduped.append(m)
        return deduped

    @classmethod
    def _create_genai_client(cls, api_key: Optional[str] = None) -> genai.Client:
        """
        Initializes the GenAI client.
        1. Uses cached serviceAccountKey credentials if the file exists (local dev / mounted secret).
        2. On Google Cloud Run / GCP, automatically uses Vertex AI with Application Default Credentials (ADC).
        3. Falls back to API Key (Google AI Studio) if Vertex AI ADC is unavailable.
        """
        cred_path = settings.FIREBASE_CREDENTIALS_PATH or "serviceAccountKey.json"
        project = settings.FIREBASE_PROJECT_ID or "ai-content-manager-c54ab"

        if os.path.exists(cred_path):
            if cls._cached_credentials is None or cls._cached_credentials_path != cred_path:
                cls._cached_credentials = service_account.Credentials.from_service_account_file(
                    cred_path,
                    scopes=["https://www.googleapis.com/auth/cloud-platform"]
                )
                cls._cached_credentials_path = cred_path
            return genai.Client(
                vertexai=True,
                project=project,
                location="global",
                credentials=cls._cached_credentials
            )

        # On Cloud Run, Google Application Default Credentials (ADC) are injected automatically
        try:
            return genai.Client(
                vertexai=True,
                project=project,
                location="global"
            )
        except Exception as e:
            logger.warning(f"[ImageGen] Vertex AI ADC initialization skipped/failed: {e}. Falling back to API Key.")

        effective_key = api_key or settings.GOOGLE_API_KEY
        return genai.Client(api_key=(effective_key or "").strip())

    @classmethod
    async def generate_and_store_image(
        cls,
        prompt: str,
        article_id: str,
        image_type: str = "hero",
        aspect_ratio: str = "16:9",
        api_key: Optional[str] = None,
        domain: str = "general"
    ) -> Dict[str, Any]:
        """
        Invokes Google AI Image models via Vertex AI to generate an image, uploads the resulting
        bytes to Firebase Storage, and returns the visual asset metadata.
        """
        is_hero = (image_type.lower() == "hero")
        stylized_prompt = cls._build_stylized_prompt(prompt, domain=domain, is_hero=is_hero)

        negative_prompt = (
            "text, typography, words, letters, subtitles, watermarks, logos, "
            "low quality, blurry, cartoon, anime, 3d render, distorted faces, "
            "extra fingers, deformed limbs, oversaturated neon"
        )

        candidate_models = cls._get_candidate_models()
        logger.info(f"[ImageGen] Generating {image_type} visual ({aspect_ratio}) using Google Vertex AI...")

        client = cls._create_genai_client(api_key=api_key)

        def _call_model(model_name: str) -> bytes:
            logger.info(f"[ImageGen] Requesting generation with model: {model_name}")
            
            # Gemini Native Image Models (e.g. gemini-3.1-flash-lite-image, gemini-2.5-flash-image)
            if "gemini" in model_name.lower():
                response = client.models.generate_content(
                    model=model_name,
                    contents=stylized_prompt,
                    config=types.GenerateContentConfig(
                        response_modalities=["IMAGE"],
                        image_config=types.ImageConfig(
                            aspect_ratio=aspect_ratio
                        )
                    )
                )
                if not response.candidates or not response.candidates[0].content or not response.candidates[0].content.parts:
                    raise RuntimeError(f"Model {model_name} returned no content parts.")
                for part in response.candidates[0].content.parts:
                    if part.inline_data and part.inline_data.data:
                        return part.inline_data.data
                raise RuntimeError(f"Model {model_name} completed without returning image bytes.")

            # Standalone Imagen Models use generate_images
            else:
                response = client.models.generate_images(
                    model=model_name,
                    prompt=stylized_prompt,
                    config=types.GenerateImagesConfig(
                        number_of_images=1,
                        aspect_ratio=aspect_ratio,
                        output_mime_type="image/jpeg",
                        person_generation="allow_adult",
                        safety_filter_level="block_medium_and_above",
                        add_watermark=False,
                        negative_prompt=negative_prompt
                    )
                )
                if not response.generated_images:
                    raise RuntimeError(f"Model {model_name} returned no generated images.")
                return response.generated_images[0].image.image_bytes

        loop = asyncio.get_running_loop()
        image_bytes: Optional[bytes] = None
        model_used = candidate_models[0]
        last_error = None

        for model_name in candidate_models:
            try:
                image_bytes = await loop.run_in_executor(None, _call_model, model_name)
                model_used = model_name
                logger.info(f"[ImageGen] Successfully generated image bytes using {model_name}")
                break
            except Exception as e:
                last_error = e
                logger.warning(f"[ImageGen] Model {model_name} failed: {e}")

        if not image_bytes:
            raise RuntimeError(
                f"[ImageGen] Google image generation failed across all candidate models. Last error: {last_error}"
            )

        # 2. Upload directly to Firebase Storage (non-blocking)
        # Keep hero as JPEG for 100% native social media API compatibility (Instagram/Facebook/LinkedIn);
        # use WebP for in-article content visuals to minimize blog page payload.
        unique_id = uuid.uuid4().hex[:8]
        if is_hero:
            ext, content_type, quality = "jpg", "image/jpeg", 85
        else:
            ext, content_type, quality = "webp", "image/webp", 82

        filename = f"{image_type}_{unique_id}.{ext}"
        storage_path = f"articles/{article_id}/images/{filename}"

        public_url = await asyncio.to_thread(
            StorageService.upload_image_bytes,
            image_bytes=image_bytes,
            destination_path=storage_path,
            content_type=content_type,
            optimize_quality=quality
        )

        return {
            "type": image_type,
            "url": public_url,
            "alt": prompt,
            "caption": f"Visual illustration: {prompt}",
            "source": f"AI Generated (Google {model_used})",
            "storage_path": storage_path
        }
