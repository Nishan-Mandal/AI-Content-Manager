# NeedMet AI Blog Engine 🚀

An autonomous, headless, API-first, domain-adaptive, deep-research automated blog generation platform powered by **FastAPI**, **LangGraph**, **Google Gemini**, **Firebase (Firestore & Cloud Storage)**, and **Tavily**.

---

## 🏛️ Architectural Highlights

1. **100% Headless & REST API-First**: Designed as a backend engine for enterprise platforms and CMS integrations.
2. **Fast Async Acceptance (< 50ms)**: Returns `HTTP 202 Accepted` with a generation tracking ID and real-time polling endpoint. Long-running multi-agent pipelines run safely in the background with client-disconnect resilience.
3. **Event-Driven Webhook Delivery**: Dispatches completed articles via push webhooks with HMAC-SHA256 signatures and exponential retry backoff.
4. **Domain-Adaptive Strategy Engine**: Automatically tailors research modifiers, brand voice, forbidden cliches, and visual styles across 5 industry archetypes:
   - `tech` (DevOps, SRE, AI/ML Architecture)
   - `fintech` (Risk, Treasury, Regulatory Compliance, SEC)
   - `health` (Clinical Depth, PubMed, Study Citations, Medical Disclaimers)
   - `b2b_saas` (Enterprise ROI, TCO, CAC/LTV, Funnel Economics)
   - `d2c` (Lifestyle Narrative, Consumer Trends, Buyer Checklists)
5. **Anti-Duplication Vector Memory**: Prevents topic cannibalization using Gemini embeddings (`text-embedding-004`) and cosine similarity thresholds (< 0.75).
6. **Unified Quality & Fact Critic**: 5-dimension rubric (Factual Grounding, Domain Depth, Information Density, Actionability, Brand Alignment) with an automatic 2-iteration circuit breaker.
7. **In-Article Visuals & Firebase Storage**: Generates SEO-optimized Hero images and inline diagrams uploaded directly to Firebase Cloud Storage.
8. **Post-Generation Surgical AI Refinement & Version Control**: Enables precision section/selection rewrites (`POST /api/v1/articles/{id}/refine`), manual patching, and 1-click version rollback with full snapshot history.
9. **Tiered Observability**: High-visibility console logging with Loguru + step-by-step chronological progress tracking in Firestore (`generation_logs/{generation_id}`).

---

## 📁 Project Structure

```
NeedMet-Blog/
├── backend/
│   ├── app/
│   │   ├── main.py                     # FastAPI Application Entrypoint & Lifespan
│   │   ├── config.py                   # Pydantic BaseSettings (.env loader)
│   │   ├── core/
│   │   │   ├── logger.py               # Loguru Console & File Logger
│   │   │   ├── firebase.py             # Singleton Firestore & Storage Client
│   │   │   ├── llm_factory.py          # Google Gemini Models Factory
│   │   │   ├── embeddings.py           # Gemini Vector & Cosine Similarity Engine
│   │   │   ├── markdown_sync.py        # HTML Sync, Reading Time, Slugs, JSON-LD Schema
│   │   │   └── webhook_dispatcher.py   # HMAC-SHA256 Webhook Dispatcher with Retries
│   │   ├── schemas/                    # Pydantic Schemas & DTOs
│   │   │   ├── business.py             # Business Profile CRUD Schemas
│   │   │   ├── article.py              # Article Generation & Response Schemas
│   │   │   ├── review.py               # 5-Dimension Critic & Audit Rubric Schemas
│   │   │   ├── log.py                  # Step-by-Step Generation Tracking Schemas
│   │   │   ├── webhook.py              # Webhook Payload & Delivery Log Schemas
│   │   │   └── refinement.py           # Surgical Edit, Patch, & Rollback Schemas
│   │   ├── repositories/               # Firestore DAO & Data Access Layer
│   │   │   ├── base_repository.py      # Base CRUD with Mock Fallback Safety
│   │   │   ├── business_repository.py  # Business Profiles & Vector History
│   │   │   ├── article_repository.py   # Article CRUD & Version Snapshots
│   │   │   └── log_repository.py       # Chronological Step Logging
│   │   ├── domain_engine/              # Domain-Adaptive Strategy Engine
│   │   │   ├── base_strategy.py        # Abstract Strategy Base Class
│   │   │   ├── factory.py              # DomainStrategyFactory
│   │   │   └── strategies/             # Tech, FinTech, Health, B2B, D2C strategies
│   │   ├── agents/                     # LangGraph Multi-Agent Pipeline
│   │   │   ├── state.py                # TypedDict BlogState Definition
│   │   │   ├── base_node.py            # Base Node with Timing & Step Tracking
│   │   │   ├── graph.py                # StateGraph Orchestration & Router
│   │   │   ├── surgical_editor.py      # Markdown Section & Selection Splice Engine
│   │   │   ├── prompts/                # Domain & Critic System Prompts
│   │   │   └── nodes/                  # Context, Topic, Research, Outline, Writer, Reviewer, Refiner, Visuals, SEO, Persister, Webhook
│   │   ├── services/                   # Business Logic & Orchestration Layer
│   │   │   ├── business_service.py     # Client Registration & Guidelines
│   │   │   ├── article_service.py      # Async Generation & Status Polling
│   │   │   └── refinement_service.py   # Surgical AI Edits, Patches, Rollback
│   │   └── api/                        # API Routing & Endpoints
│   │       ├── dependencies.py         # Service Dependency Injection
│   │       └── v1/                     # Businesses, Articles, Refinements, Logs
│   └── tests/                          # Comprehensive Pytest Suite
├── .env.example                        # Environment Variable Configuration Template
├── requirements.txt                    # Python Dependencies
├── pytest.ini                          # Test Runner Configuration
└── Readme.MD                           # System Documentation
```

---

## ⚙️ Environment Variables Configuration

Create a `.env` file in the root directory following `.env.example`:

```ini
# Server Configuration
APP_NAME=NeedMet-Blog-Engine
APP_ENV=development
PORT=8000
DEBUG=true

# Google Gemini Models (API keys are strictly provided per business)
GEMINI_WRITER_MODEL=gemini-2.0-flash
GEMINI_OUTLINE_MODEL=gemini-2.0-flash
GEMINI_CRITIC_MODEL=gemini-2.0-flash
GEMINI_REVIEW_MODEL=gemini-2.0-flash

# Live Web Search (Tavily)
TAVILY_API_KEY=your-tavily-api-key-here

# Firebase Minimal Credentials (Firestore & Storage Bucket)
FIREBASE_PROJECT_ID=your-firebase-project-id
FIREBASE_STORAGE_BUCKET=your-project-id.appspot.com
FIREBASE_CREDENTIALS_PATH=serviceAccountKey.json

# LangSmith Tracing (Optional)
LANGCHAIN_TRACING_V2=false
LANGCHAIN_ENDPOINT=https://api.smith.langchain.com
LANGCHAIN_API_KEY=your-langsmith-api-key-here
LANGCHAIN_PROJECT=needmet-blog-engine
```

---

## 🚀 Running the Platform

### 1. Install Dependencies
```bash
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Start the FastAPI Server
```bash
python -m uvicorn app.main:app --app-dir backend --reload --port 8000
```
- Interactive Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
- Alternative ReDoc: [http://localhost:8000/redoc](http://localhost:8000/redoc)

### 3. Run Automated Tests
```bash
.\venv\Scripts\python -m pytest backend/tests -v
```

---

## 📡 REST API Reference

### 1. Business Profiles (`/api/v1/businesses`)
- `POST /api/v1/businesses`: Register new business profile with domain archetype, ICP, brand tone, and custom `gemini_api_key`.
  ```json
  {
    "business_name": "CloudScale AI",
    "domain": "cloudscale.io",
    "industry_domain": "tech",
    "target_audience": "Principal Architects and SREs",
    "gemini_api_key": "AIzaSy..."
  }
  ```
- `GET /api/v1/businesses/{business_id}`: Retrieve profile configuration.
- `PATCH /api/v1/businesses/{business_id}`: Update brand voice, content pillars, webhooks, or `gemini_api_key`.
- `GET /api/v1/businesses`: List registered businesses.

### 2. Autonomous Article Generation (`/api/v1/articles`)
- `POST /api/v1/articles/generate` (Returns `HTTP 202 Accepted` in < 50ms):
  ```json
  {
    "business_id": "biz_12345",
    "target_keyword": "Zero-Trust Architecture in Kubernetes",
    "word_count_target": 2200,
    "gemini_api_key": "optional_per_request_override"
  }
  ```
- `GET /api/v1/articles/{generation_id}/status`: Poll real-time progress percentage and active step.
- `GET /api/v1/articles/{article_id}`: Retrieve complete article (Markdown, semantic HTML, CDN images, citations, and Schema.org JSON-LD).
- `GET /api/v1/articles?business_id=biz_12345`: List articles for a business.

### 3. Surgical Refinement & Version Control (`/api/v1/articles`)
- `POST /api/v1/articles/{article_id}/refine`: Targeted AI rewrite on a section, paragraph, or CTA.
  ```json
  {
    "scope": "section",
    "target_section_heading": "Implementation Challenges",
    "instruction": "Add a concrete code snippet demonstrating Istio Mutual TLS configuration."
  }
  ```
- `PATCH /api/v1/articles/{article_id}`: Manual metadata and Markdown patching.
- `POST /api/v1/articles/{article_id}/rollback`: 1-Click restoration to any historical snapshot.
  ```json
  {
    "version_number": 1
  }
  ```
- `GET /api/v1/articles/{article_id}/versions`: View complete chronological version history with change summaries.

### 4. Generation Lifecycle Observability (`/api/v1/logs`)
- `GET /api/v1/logs/{generation_id}`: Inspect step-by-step Firestore execution records, per-step timing, summaries, and errors.