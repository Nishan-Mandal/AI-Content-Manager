from typing import Dict, Any, Optional
from app.agents.base_node import BaseAgentNode
from app.agents.state import BlogState
from app.services.social_publisher_service import social_publisher_service
from app.repositories.article_repository import article_repository
from app.core.logger import logger

class SocialMediaPublisherNode(BaseAgentNode):
    """
    Agent node that executes outbound API calls to publish finalized social posts
    to business-configured channels (Facebook, Instagram, LinkedIn).
    Executes each platform in an isolated try/except block for resilient delivery.
    """

    @property
    def step_name(self) -> str:
        return "social_media_publishing"

    @property
    def display_name(self) -> str:
        return "Social Media Auto-Publishing"

    @property
    def progress_percentage(self) -> int:
        return 98

    async def execute(self, state: BlogState) -> Dict[str, Any]:
        posts = state.get("social_media_posts", {})
        if not posts:
            summary = "Skipped social publishing (no posts generated or platforms active)."
            logger.info(f"[SocialMediaPublisher] {summary}")
            return {
                "social_posting_results": {},
                f"{self.step_name}_summary": summary
            }

        business = state.get("business_profile", {})
        raw_creds = business.get("social_credentials") or {}
        creds: Dict[str, Any] = raw_creds.model_dump() if hasattr(raw_creds, "model_dump") else raw_creds

        article_id = state.get("article_id")
        topic = state.get("chosen_topic", "Article")
        article_url = state.get("article_url")
        hero_image_url = state.get("hero_image_url")
        results: Dict[str, Any] = {}

        # 1. Publish to Facebook Page
        if "facebook" in posts:
            fb_post = posts["facebook"]
            fb_page_id = creds.get("facebook_page_id")
            fb_token = creds.get("facebook_access_token")

            if not fb_page_id or not fb_token:
                logger.warning("[SocialMediaPublisher] Facebook selected but missing credentials in business profile.")
                results["facebook"] = {
                    "status": "skipped",
                    "reason": "Missing facebook_page_id or facebook_access_token in business profile"
                }
            else:
                try:
                    res = await social_publisher_service.publish_facebook(
                        page_id=fb_page_id,
                        access_token=fb_token,
                        message=fb_post.get("content") or fb_post.get("message", ""),
                        image_url=fb_post.get("image_url") or hero_image_url,
                        article_url=fb_post.get("article_link") or article_url
                    )
                    results["facebook"] = {"status": "published", **res}
                except Exception as e:
                    logger.error(f"[SocialMediaPublisher] Facebook posting failed: {e}")
                    results["facebook"] = {"status": "failed", "error": str(e)}

        # 2. Publish to Instagram Professional Account
        if "instagram" in posts:
            ig_post = posts["instagram"]
            ig_account_id = creds.get("instagram_account_id")
            ig_token = creds.get("instagram_access_token") or creds.get("facebook_access_token")
            img_url = ig_post.get("image_url") or hero_image_url

            if not ig_account_id or not ig_token:
                logger.warning("[SocialMediaPublisher] Instagram selected but missing credentials in business profile.")
                results["instagram"] = {
                    "status": "skipped",
                    "reason": "Missing instagram_account_id or instagram_access_token in business profile"
                }
            elif not img_url:
                logger.warning("[SocialMediaPublisher] Instagram posting skipped: no public image URL available.")
                results["instagram"] = {
                    "status": "skipped",
                    "reason": "Instagram requires a public hero_image_url"
                }
            else:
                caption = ig_post.get("content") or ig_post.get("caption", "")
                hashtags = ig_post.get("hashtags", [])
                if hashtags:
                    tags_str = " ".join(f"#{t.strip('#')}" for t in hashtags)
                    caption = f"{caption}\n\n{tags_str}"

                try:
                    res = await social_publisher_service.publish_instagram(
                        ig_user_id=ig_account_id,
                        access_token=ig_token,
                        image_url=img_url,
                        caption=caption
                    )
                    results["instagram"] = {"status": "published", **res}
                except Exception as e:
                    logger.error(f"[SocialMediaPublisher] Instagram posting failed: {e}")
                    results["instagram"] = {"status": "failed", "error": str(e)}

        # 3. Publish to LinkedIn (Company Page or Profile)
        if "linkedin" in posts:
            li_post = posts["linkedin"]
            li_author_urn = creds.get("linkedin_author_urn")
            li_token = creds.get("linkedin_access_token")

            if not li_author_urn or not li_token:
                logger.warning("[SocialMediaPublisher] LinkedIn selected but missing credentials in business profile.")
                results["linkedin"] = {
                    "status": "skipped",
                    "reason": "Missing linkedin_author_urn or linkedin_access_token in business profile"
                }
            else:
                commentary = li_post.get("content") or li_post.get("commentary", "")
                hashtags = li_post.get("hashtags", [])
                if hashtags:
                    tags_str = " ".join(f"#{t.strip('#')}" for t in hashtags)
                    commentary = f"{commentary}\n\n{tags_str}"

                try:
                    res = await social_publisher_service.publish_linkedin(
                        author_urn=li_author_urn,
                        access_token=li_token,
                        commentary=commentary,
                        title=topic,
                        article_url=li_post.get("article_link") or article_url,
                        image_url=li_post.get("image_url") or hero_image_url
                    )
                    results["linkedin"] = {"status": "published", **res}
                except Exception as e:
                    logger.error(f"[SocialMediaPublisher] LinkedIn posting failed: {e}")
                    results["linkedin"] = {"status": "failed", "error": str(e)}

        # 4. Save publishing telemetry to Firestore article document
        if article_id:
            await article_repository.update_doc(article_id, {
                "social_posting_results": results
            })
            logger.info(f"[SocialMediaPublisher] Updated article {article_id} with social posting telemetry.")

        published_count = sum(1 for r in results.values() if r.get("status") == "published")
        summary = f"Processed {len(results)} channel(s): {published_count} published, {len(results) - published_count} failed/skipped."
        logger.info(f"[SocialMediaPublisher] {summary}")

        return {
            "social_posting_results": results,
            f"{self.step_name}_summary": summary
        }

