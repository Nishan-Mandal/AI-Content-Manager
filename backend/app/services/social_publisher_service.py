import httpx
import asyncio
import re
from typing import Dict, Any, Optional
from app.config import settings
from urllib.parse import quote
from app.core.logger import logger

class SocialPublisherService:
    """
    Service responsible for publishing content to external social media platforms
    via official REST APIs (Meta Graph API for Facebook/Instagram, LinkedIn REST API).
    """

    @staticmethod
    def append_utm(url: Optional[str], platform: str) -> Optional[str]:
        """Appends Google Analytics 4 UTM parameters for SEO and referral tracking."""
        if not url:
            return None
        sep = "&" if "?" in url else "?"
        return f"{url}{sep}utm_source={platform}&utm_medium=social&utm_campaign=blog_promo"

    @classmethod
    async def publish_facebook(
        cls,
        page_id: str,
        access_token: str,
        message: str,
        image_url: Optional[str] = None,
        article_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Publishes a photo post with caption and backlink to a Facebook Page.
        """
        target_link = cls.append_utm(article_url, "facebook")
        # Strip any raw article_url or duplicate URLs the LLM may have included so the link appears exactly once
        clean_message = message
        if article_url:
            clean_message = re.sub(
                rf"(?:Read more:\s*)?{re.escape(article_url)}(?:\?[^\s]*)?",
                "",
                clean_message,
                flags=re.IGNORECASE,
            ).strip()
        full_caption = f"{clean_message}\n\nRead more: {target_link}" if target_link else clean_message

        # Resolve Page Access Token if a User Access Token was provided
        effective_token = access_token
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                acc_resp = await client.get(
                    "https://graph.facebook.com/v19.0/me/accounts",
                    params={"access_token": access_token}
                )
                if acc_resp.status_code == 200:
                    accounts_data = acc_resp.json().get("data", [])
                    for acc in accounts_data:
                        if str(acc.get("id")) == str(page_id) and acc.get("access_token"):
                            effective_token = acc.get("access_token")
                            logger.info(f"[SocialPublisher] Automatically resolved Page Access Token for Facebook Page {page_id}")
                            break
            except Exception as e:
                logger.debug(f"[SocialPublisher] Page token auto-resolution skipped: {e}")

            # If image is present, publish as photo post; otherwise feed post
            if image_url:
                endpoint = f"https://graph.facebook.com/v19.0/{page_id}/photos"
                data = {
                    "url": image_url,
                    "caption": full_caption,
                    "access_token": effective_token
                }
            else:
                endpoint = f"https://graph.facebook.com/v19.0/{page_id}/feed"
                data = {
                    "message": full_caption,
                    "access_token": effective_token
                }
                if target_link:
                    data["link"] = target_link

            resp = await client.post(endpoint, data=data)
            data_resp = resp.json()

            if resp.status_code >= 400:
                err_detail = data_resp.get("error", {}).get("message", resp.text)
                logger.error(f"[SocialPublisher] Facebook publish failed (HTTP {resp.status_code}): {err_detail}")
                raise RuntimeError(f"Facebook API error: {err_detail}")

            post_id = data_resp.get("id") or data_resp.get("post_id")
            logger.info(f"[SocialPublisher] Successfully posted to Facebook Page {page_id} (Post ID: {post_id})")
            return {
                "post_id": post_id,
                "url": f"https://facebook.com/{post_id}" if post_id else None
            }

    @classmethod
    async def publish_instagram(
        cls,
        ig_user_id: str,
        access_token: str,
        image_url: str,
        caption: str
    ) -> Dict[str, Any]:
        """
        Publishes an image post to an Instagram Professional account via the 2-step Container API.
        """
        if not image_url:
            raise ValueError("Instagram publishing requires a public image URL (hero_image_url).")

        # Instagram captions do not support clickable links: strip any raw URLs and ensure a 'link in bio' CTA
        clean_caption = re.sub(r"https?://\S+", "", caption).strip()
        clean_caption = re.sub(r"\n{3,}", "\n\n", clean_caption)
        if "bio" not in clean_caption.lower():
            clean_caption = f"{clean_caption}\n\nRead the full guide — link in bio!"

        effective_image_url = image_url

        async with httpx.AsyncClient(timeout=35.0) as client:
            # 1. Inspect image aspect ratio (Meta strictly requires 0.8 <= w/h <= 1.91)
            # If outside this range, dynamically route through our /api/v1/media/crop auto-cropper
            try:
                head_resp = await client.get(image_url, timeout=10.0, follow_redirects=True)
                if head_resp.status_code == 200:
                    import io
                    from PIL import Image
                    with Image.open(io.BytesIO(head_resp.content)) as im:
                        w, h = im.size
                        ratio = round(w / h, 2) if h else 1.0
                        is_jpeg = (im.format or "").upper() in ("JPEG", "JPG")
                        if ratio < 0.8 or ratio > 1.91 or not is_jpeg:
                            
                            base_url = getattr(settings, "SERVER_BASE_URL", "").rstrip("/")
                            if not base_url:
                                base_url = "https://needmet-blog-engine-772739477079.us-central1.run.app"
                            effective_image_url = f"{base_url}/api/v1/media/crop?url={quote(image_url, safe='')}"
                            logger.info(
                                f"[SocialPublisher] Image ({w}x{h}, ratio={ratio}, format={im.format}) routed to cropper/JPEG converter: {effective_image_url}"
                            )
            except Exception as e:
                logger.debug(f"[SocialPublisher] Aspect ratio inspection skipped: {e}")

            # 2. Create Media Container
            container_url = f"https://graph.facebook.com/v19.0/{ig_user_id}/media"
            c_resp = await client.post(container_url, data={
                "image_url": effective_image_url,
                "caption": clean_caption,
                "access_token": access_token
            })
            c_data = c_resp.json()

            if c_resp.status_code >= 400:
                err_detail = c_data.get("error", {}).get("message", c_resp.text)
                logger.error(f"[SocialPublisher] Instagram container creation failed: {err_detail}")
                raise RuntimeError(f"Instagram Container error: {err_detail}")

            creation_id = c_data.get("id")
            if not creation_id:
                raise RuntimeError("Instagram did not return a valid container creation_id.")

            # 2. Poll Instagram container status until ready (avoids "Media ID is not available" race condition)
            status_url = f"https://graph.facebook.com/v19.0/{creation_id}"
            max_attempts = 12
            delay_sec = 2.0
            ready = False

            for attempt in range(max_attempts):
                s_resp = await client.get(status_url, params={
                    "fields": "status_code,status",
                    "access_token": access_token
                })
                s_data = s_resp.json()
                status_code = s_data.get("status_code")

                if status_code == "FINISHED":
                    ready = True
                    break
                elif status_code in ("ERROR", "EXPIRED"):
                    err_msg = s_data.get("status", "Media container processing failed")
                    logger.error(f"[SocialPublisher] Instagram container {creation_id} failed: {err_msg}")
                    raise RuntimeError(f"Instagram container failed with status {status_code}: {err_msg}")

                logger.info(f"[SocialPublisher] Waiting for Instagram media {creation_id} (status={status_code}, attempt={attempt+1}/{max_attempts})...")
                await asyncio.sleep(delay_sec)

            if not ready:
                raise RuntimeError("Instagram media container timed out before reaching FINISHED status.")

            # 3. Publish Media Container
            publish_url = f"https://graph.facebook.com/v19.0/{ig_user_id}/media_publish"
            p_resp = await client.post(publish_url, data={
                "creation_id": creation_id,
                "access_token": access_token
            })
            p_data = p_resp.json()

            if p_resp.status_code >= 400:
                err_detail = p_data.get("error", {}).get("message", p_resp.text)
                logger.error(f"[SocialPublisher] Instagram publish failed: {err_detail}")
                raise RuntimeError(f"Instagram Publish error: {err_detail}")

            media_id = p_data.get("id")
            logger.info(f"[SocialPublisher] Successfully published to Instagram (Media ID: {media_id})")
            return {
                "media_id": media_id
            }

    @classmethod
    async def publish_linkedin(
        cls,
        author_urn: str,
        access_token: str,
        commentary: str,
        title: str,
        article_url: Optional[str] = None,
        image_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Publishes an article share with commentary and UTM backlink to LinkedIn.
        """
        target_link = cls.append_utm(article_url, "linkedin")
        # Ensure LinkedIn commentary includes the clickable tracked URL exactly once
        clean_commentary = commentary
        if article_url:
            clean_commentary = re.sub(
                rf"(?:Read more:\s*)?{re.escape(article_url)}(?:\?[^\s]*)?",
                "",
                clean_commentary,
                flags=re.IGNORECASE,
            ).strip()
        if target_link:
            clean_commentary = f"{clean_commentary}\n\nRead more: {target_link}"

        endpoint = "https://api.linkedin.com/v2/ugcPosts"
        headers = {
            "Authorization": f"Bearer {access_token}",
            "X-Restli-Protocol-Version": "2.0.0",
            "Content-Type": "application/json"
        }

        has_link = bool(target_link)
        media_list = []
        if has_link:
            media_list.append({
                "status": "READY",
                "originalUrl": target_link,
                "title": {"text": title}
            })

        payload = {
            "author": author_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": clean_commentary},
                    "shareMediaCategory": "ARTICLE" if has_link else "NONE",
                    "media": media_list
                }
            },
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"}
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(endpoint, json=payload, headers=headers)
            if resp.status_code >= 400:
                logger.error(f"[SocialPublisher] LinkedIn publish failed (HTTP {resp.status_code}): {resp.text}")
                raise RuntimeError(f"LinkedIn API error ({resp.status_code}): {resp.text[:250]}")

            data_resp = resp.json()
            urn = data_resp.get("id")
            logger.info(f"[SocialPublisher] Successfully published to LinkedIn (URN: {urn})")
            return {
                "urn": urn,
                "url": f"https://www.linkedin.com/feed/update/{urn}" if urn else None
            }

social_publisher_service = SocialPublisherService()

