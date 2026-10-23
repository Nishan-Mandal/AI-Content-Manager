# Business Cloud Functions

Clean 2-function integration between your business and the deployed **NeedMet-Blog Engine**.

---

## 1. `main.py` Overview

- **`schedule_blog_generation`**: Triggered periodically by Cloud Scheduler. Calls NeedMet-Blog's `/api/v1/articles/generate` with your `BUSINESS_ID` and `WEBHOOK_URL`.
- **`receive_article_webhook`**: HTTP Webhook called by NeedMet-Blog upon generation completion. Fetches the article from `/api/v1/articles/{article_id}` and saves it directly into your Firestore `articles` collection.

---

## 2. Environment Variables

Set these in your Cloud Functions environment:

```ini
NEEDMET_BLOG_BASE_URL=https://your-deployed-needmet-url.run.app
BUSINESS_ID=your_business_id
WEBHOOK_URL=https://us-central1-your-project.cloudfunctions.net/receive_article_webhook
FIRESTORE_ARTICLES_COLLECTION=articles
```

---

## 3. Schedule Configuration

In `main.py`, the scheduled function runs daily at 5:00 PM:
```python
@scheduler_fn.on_schedule(schedule="0 17 * * *", timezone="Asia/Kolkata")
def schedule_blog_generation(event: scheduler_fn.ScheduledEvent) -> None:
    ...
```
*(Adjust `timezone` to your local IANA timezone, e.g. `"Asia/Kolkata"`, `"UTC"`, or `"America/New_York"`).*

---

## 4. Deployment via Firebase CLI (Recommended)

### A. Isolate from Existing Functions
To prevent Firebase from deleting or interfering with other functions in your project, `firebase.json` specifies a dedicated codebase:
```json
{
  "functions": [
    {
      "source": ".",
      "codebase": "needmet-blog",
      ...
    }
  ]
}
```

### B. Deployment Steps

1. **Verify your active project:**
   ```bash
   firebase use needmet-partial
   # Or: firebase use <your-project-id>
   ```

2. **Step 1 - Deploy the Webhook function:**
   ```bash
   firebase deploy --only functions:receive_article_webhook
   ```
   Copy the deployed HTTPS URL from the terminal output.

3. **Step 2 - Update `.env`:**
   Paste the webhook URL into `business_cloud_functions/.env`:
   ```ini
   WEBHOOK_URL=https://<region>-<project-id>.cloudfunctions.net/receive_article_webhook
   ```

4. **Step 3 - Deploy all functions in this codebase:**
   ```bash
   firebase deploy --only functions:needmet-blog
   ```
   *(Or deploy specifically: `firebase deploy --only functions:schedule_blog_generation,functions:receive_article_webhook`)*

---

## 5. Alternative: Deployment via gcloud CLI

```bash
# 1. Deploy Webhook Function
gcloud functions deploy receive_article_webhook \
  --gen2 \
  --runtime=python311 \
  --region=us-central1 \
  --entry-point=receive_article_webhook \
  --trigger-http \
  --allow-unauthenticated

# 2. Deploy Scheduler Function
gcloud functions deploy schedule_blog_generation \
  --gen2 \
  --runtime=python311 \
  --region=us-central1 \
  --entry-point=schedule_blog_generation \
  --trigger-http \
  --no-allow-unauthenticated
```
