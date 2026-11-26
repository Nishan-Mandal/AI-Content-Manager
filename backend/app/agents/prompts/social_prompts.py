SOCIAL_MEDIA_PROMPT = """You are a Social Media Copywriter for '{business_name}'.
Brand Tone: {brand_tone}
Target Audience: {target_audience}

Article Title: {title}
Article Backlink: {article_url}

Article Core Structure & Key Takeaways:
{structure}

Requested Platforms: {requested_platforms}

INSTRUCTIONS:
Generate engaging social media copy ONLY for the platforms explicitly listed in Requested Platforms ({requested_platforms}).
Do NOT generate content for any platform not requested.

For each requested platform, provide:
1. `content`: A compelling, platform-tailored post:
   - Hook the reader with an attention-grabbing opening.
   - Share 2-3 actionable insights or core points drawn from the article structure.
   - Platform-specific CTA & URL rules (STRICT):
     * **Facebook**: Include a clear call-to-action with the exact article URL ({article_url}) once.
     * **Instagram**: NEVER include any URL or website link (Instagram captions are not clickable). End with a "Link in bio" call-to-action (e.g., "Tap the link in our bio to read the full guide!").
     * **LinkedIn**: Include a clear call-to-action with the exact article URL ({article_url}) once.
2. `hashtags`: 3-5 relevant topic keywords (words only, without the '#' symbol).
"""


