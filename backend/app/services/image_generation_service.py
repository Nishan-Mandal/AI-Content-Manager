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
    (gemini-2.5-flash-image / gemini-3.1-flash-lite-image / Imagen), dynamically
    optimizing prompts for editorial domain quality, and persisting images directly
    to Firebase Cloud Storage.
    """

    @classmethod
    def _build_stylized_prompt(cls, topic_or_heading: str, domain: str = "general", is_hero: bool = True) -> str:
        """
        Transforms an outline headline or topic query into a rich, photorealistic visual prompt,
        tailored to the business industry domain and composition specs.
        """
        domain_lower = domain.lower()
        if "tech" in domain_lower:
            domain_context = (
                "modern enterprise tech command center or data center, sleek server hardware with subtle "
                "cool-blue and amber LED indicators, clean glass partitions, minimal dark aesthetic"
            )
        elif "fintech" in domain_lower:
            domain_context = (
                "sunlit architectural executive office, sleek thin laptop displaying clean geometric "
                "financial data charts, Scandinavian minimalist interior, warm natural lighting"
            )
        elif "health" in domain_lower:
            domain_context = (
                "pristine modern medical laboratory or clinical consultation suite, high-tech diagnostic "
                "equipment, soft warm sterile lighting, empathetic and professional ambiance"
            )
        elif "d2c" in domain_lower or "retail" in domain_lower or "lifestyle" in domain_lower:
            domain_context = (
                "authentic lifestyle editorial product tabletop, natural morning sunlight, warm organic textures, "
                "earthy tones, commercial studio aesthetic"
            )
        else: # b2b, consulting, general
            domain_context = (
                "modern collaborative corporate boardroom, glass whiteboards, professional team members engaged in strategy, "
                "natural bright office daylight, clean executive background"
            )

        composition = (
            "cinematic wide-angle hero composition, ultra-photorealistic, high-end commercial editorial photography, "
            "shot on Hasselblad 50mm f/2.8 lens, shallow depth of field, directional soft diffused studio lighting, "
            "crisp focus, 8k resolution"
            if is_hero else
            "editorial documentary photography, photorealistic detail, natural workplace textures, "
            "soft ambient lighting, 50mm lens perspective, 8k resolution"
        )

        clean_topic = topic_or_heading.replace("#", "").replace("*", "").strip()
        prompt = (
            f"Commercial editorial photograph illustrating the theme: {clean_topic}. "
            f"Environment context: {domain_context}. "
            f"Camera & lighting specs: {composition}. "
            "Strictly no text, no typography, no letters, no words, no watermarks, no logos, no cartoon elements."
        )
        return prompt

    @classmethod
    def _get_candidate_models(cls) -> List[str]:
        """Returns ordered list of candidate image models to try (primary -> fallback)."""
        models = [
            getattr(settings, "IMAGEN_MODEL", "gemini-2.5-flash-image"),
            "gemini-2.5-flash-image",
            getattr(settings, "IMAGEN_FALLBACK_MODEL", "gemini-3.1-flash-lite-image"),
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
        1. Uses serviceAccountKey credentials if the file exists (local dev / mounted secret).
        2. On Google Cloud Run / GCP, automatically uses Vertex AI with Application Default Credentials (ADC).
        3. Falls back to API Key (Google AI Studio) if Vertex AI ADC is unavailable.
        """
        cred_path = settings.FIREBASE_CREDENTIALS_PATH or "serviceAccountKey.json"
        project = settings.FIREBASE_PROJECT_ID or "ai-content-manager-c54ab"

        if os.path.exists(cred_path):
            creds = service_account.Credentials.from_service_account_file(
                cred_path,
                scopes=["https://www.googleapis.com/auth/cloud-platform"]
            )
            return genai.Client(
                vertexai=True,
                project=project,
                location="us-central1",
                credentials=creds
            )

        # On Cloud Run, Google Application Default Credentials (ADC) are injected automatically
        try:
            return genai.Client(
                vertexai=True,
                project=project,
                location="us-central1"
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
            
            # Gemini Native Image Models (e.g. gemini-2.5-flash-image) use generate_content
            if "gemini" in model_name.lower():
                response = client.models.generate_content(
                    model=model_name,
                    contents=stylized_prompt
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

        # 2. Upload directly to Firebase Storage
        unique_id = uuid.uuid4().hex[:8]
        filename = f"{image_type}_{unique_id}.jpg"
        storage_path = f"articles/{article_id}/images/{filename}"

        public_url = StorageService.upload_image_bytes(
            image_bytes=image_bytes,
            destination_path=storage_path,
            content_type="image/jpeg"
        )

        return {
            "type": image_type,
            "url": public_url,
            "alt": prompt,
            "caption": f"Visual illustration: {prompt}",
            "source": f"AI Generated (Google {model_used})",
            "storage_path": storage_path
        }
