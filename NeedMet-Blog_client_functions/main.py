import os
import httpx
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

import firebase_admin
from firebase_admin import credentials, firestore
from firebase_functions import scheduler_fn, https_fn

def get_db():
    if not firebase_admin._apps:
        if os.path.exists("serviceAccountKey.json"):
            firebase_admin.initialize_app(credentials.Certificate("serviceAccountKey.json"))
        elif os.path.exists("../serviceAccountKey.json"):
            firebase_admin.initialize_app(credentials.Certificate("../serviceAccountKey.json"))
        else:
            firebase_admin.initialize_app()
    return firestore.client()

# Config
NEEDMET_BLOG_BASE_URL = os.environ.get("NEEDMET_BLOG_BASE_URL", "").rstrip("/")
BUSINESS_ID = os.environ.get("BUSINESS_ID", "")
WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "")
ARTICLES_COLLECTION = os.environ.get("FIRESTORE_ARTICLES_COLLECTION", "articles")


def _trigger_generation():
    """Helper to call NeedMet-Blog generation endpoint."""
    print("Triggering article generation...")
    payload = {
        "business_id": BUSINESS_ID,
        "webhook_url": WEBHOOK_URL,
        "word_count_target": 1500
    }
    with httpx.Client(timeout=15.0) as client:
        res = client.post(f"{NEEDMET_BLOG_BASE_URL}/api/v1/articles/generate", json=payload)
        res.raise_for_status()
        data = res.json()

    print(f"Article generation triggered successfully: {data}")
    return data


# 1. Scheduled Cloud Function (Invoked automatically on schedule by Cloud Functions)
# Schedule syntax: "0 17 * * *" = Everyday at 5:00 PM (17:00)
# Change timezone to match your local timezone (e.g., "Asia/Kolkata", "UTC", "America/New_York", etc.)
@scheduler_fn.on_schedule(schedule="0 17 * * *", timezone="Asia/Kolkata")
def schedule_blog_generation(event: scheduler_fn.ScheduledEvent) -> None:
    try:
        _trigger_generation()
    except Exception as e:
        print(f"Error triggering article generation: {e}")


# 2. Webhook Cloud Function (Invoked by NeedMet-Blog upon article completion)
@https_fn.on_request()
def receive_article_webhook(req: https_fn.Request) -> https_fn.Response:
    if req.method != "POST":
        return https_fn.Response("Method not allowed", status=405)

    data = req.get_json(silent=True) or {}
    article_id = data.get("article_id")
    event = data.get("event")

    print(f"Received webhook: event={event}, article_id={article_id}")

    if event != "article.completed" or not article_id:
        return https_fn.Response("Ignored", status=200)

    try:
        # Fetch the complete article
        with httpx.Client(timeout=30.0) as client:
            res = client.get(f"{NEEDMET_BLOG_BASE_URL}/api/v1/articles/{article_id}")
            res.raise_for_status()
            raw_article = res.json()

        # Sanitize for clean client database storage (no internal engine telemetry, citations, or SEO bloat)
        clean_article = {
            "article_id": raw_article.get("article_id", article_id),
            "title": raw_article.get("title", ""),
            "slug": raw_article.get("slug", ""),
            "description": raw_article.get("description", ""),
            "hero_image_url": raw_article.get("hero_image_url"),
            "content_markdown": raw_article.get("content_markdown", ""),
            "reading_time_minutes": raw_article.get("reading_time_minutes", 1),
            "created_at": raw_article.get("created_at")
        }

        if raw_article.get("article_url"):
            clean_article["article_url"] = raw_article.get("article_url")
        if raw_article.get("social_media_posts"):
            clean_article["social_media_posts"] = raw_article.get("social_media_posts")
        if raw_article.get("social_posting_results"):
            clean_article["social_posting_results"] = raw_article.get("social_posting_results")

        # Save to business Firestore collection
        get_db().collection(ARTICLES_COLLECTION).document(article_id).set(clean_article, merge=True)
        print(f"Successfully saved clean article '{article_id}' ({clean_article['title']}) to Firestore.")

        return https_fn.Response("Article saved successfully", status=200)
    except Exception as e:
        print(f"Error saving article from webhook: {e}")
        return https_fn.Response(f"Error: {str(e)}", status=500)
