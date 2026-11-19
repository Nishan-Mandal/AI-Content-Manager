from langgraph.graph import StateGraph, START, END
from langgraph.types import RetryPolicy
from app.agents.state import BlogState
from app.agents.nodes.context_loader import ContextLoaderNode
from app.agents.nodes.topic_discovery import TopicDiscoveryNode
from app.agents.nodes.research_agent import ResearchAgentNode
from app.agents.nodes.outline_architect import OutlineArchitectNode
from app.agents.nodes.image_agent import ImageAgentNode
from app.agents.nodes.section_writer import SectionWriterNode
from app.agents.nodes.auto_reviewer import AutoReviewerNode
from app.agents.nodes.refiner_agent import RefinerAgentNode
from app.agents.nodes.persister_agent import PersisterNode
from app.agents.nodes.social_content_generator import SocialContentGeneratorNode
from app.agents.nodes.social_media_publisher import SocialMediaPublisherNode
from app.agents.nodes.webhook_notifier import WebhookNotifierNode
from app.core.logger import logger

class BlogGenerationGraphBuilder:
    """
    Constructs and compiles the LangGraph StateGraph with conditional review routing,
    node-level retry policies, and bounded self-correction circuit breakers.
    """

    @staticmethod
    def _route_after_review(state: BlogState) -> str:
        audit = state.get("review_audit")
        iteration = state.get("review_iteration", 0)

        if not audit:
            logger.warning("[GraphRouter] No review audit present. Bypassing to Persister.")
            return "proceed_to_persister"

        if audit.passed_auto_review:
            logger.info(f"[GraphRouter] Quality approved (Score: {audit.overall_score}/10). Proceeding to Persister.")
            return "proceed_to_persister"

        if iteration >= 2:
            logger.warning(f"[GraphRouter] Circuit Breaker reached (iteration {iteration}). Finalizing best draft.")
            return "proceed_to_persister"

        logger.info(f"[GraphRouter] Score {audit.overall_score}/10 < 8.5. Routing to Surgical Refiner.")
        return "refine_draft"

    @classmethod
    def build(cls):
        builder = StateGraph(BlogState)

        # 1. Retry policies tailored by workload type
        # LLM generation policy (3 attempts for rate-limits / JSON output slips)
        llm_retry_policy = RetryPolicy(
            max_attempts=3,
            initial_interval=1.0,
            backoff_factor=2.0,
            jitter=True
        )

        # External Search APIs policy (3 attempts for transient web/image search blips)
        search_retry_policy = RetryPolicy(
            max_attempts=3,
            initial_interval=1.0,
            backoff_factor=2.0,
            jitter=True
        )

        # Webhook delivery policy (3 attempts with 2s initial delay for serverless cold-starts)
        webhook_retry_policy = RetryPolicy(
            max_attempts=3,
            initial_interval=2.0,
            backoff_factor=2.0,
            jitter=True
        )

        # 2. Register Active Nodes with Appropriate Policies
        # Database read: no retry (fail fast if business not found or missing credentials)
        builder.add_node("context_loader", ContextLoaderNode())

        # LLM nodes
        builder.add_node("topic_discovery", TopicDiscoveryNode(), retry_policy=llm_retry_policy)
        builder.add_node("outline_architect", OutlineArchitectNode(), retry_policy=llm_retry_policy)
        builder.add_node("section_writer", SectionWriterNode(), retry_policy=llm_retry_policy)
        builder.add_node("auto_reviewer", AutoReviewerNode(), retry_policy=llm_retry_policy)
        builder.add_node("refiner_agent", RefinerAgentNode(), retry_policy=llm_retry_policy)

        # External search API nodes
        builder.add_node("research_agent", ResearchAgentNode(), retry_policy=search_retry_policy)
        builder.add_node("image_agent", ImageAgentNode(), retry_policy=search_retry_policy)

        # Database write: no graph retry (Firestore SDK natively handles gRPC retries; fails fast on schema/auth errors)
        builder.add_node("persister", PersisterNode())

        # Social media generation and publishing
        builder.add_node("social_content_generator", SocialContentGeneratorNode(), retry_policy=llm_retry_policy)
        builder.add_node("social_media_publisher", SocialMediaPublisherNode(), retry_policy=search_retry_policy)

        # Outbound HTTP webhook notification
        builder.add_node("webhook_notifier", WebhookNotifierNode(), retry_policy=webhook_retry_policy)

        # 2. Add Sequential Edges
        builder.add_edge(START, "context_loader")
        builder.add_edge("context_loader", "topic_discovery")
        builder.add_edge("topic_discovery", "research_agent")
        builder.add_edge("research_agent", "outline_architect")
        builder.add_edge("outline_architect", "image_agent")
        builder.add_edge("image_agent", "section_writer")
        builder.add_edge("section_writer", "auto_reviewer")

        # 3. Add Conditional Self-Correction Loop
        builder.add_conditional_edges(
            "auto_reviewer",
            cls._route_after_review,
            {
                "proceed_to_persister": "persister",
                "refine_draft": "refiner_agent"
            }
        )
        builder.add_edge("refiner_agent", "auto_reviewer")

        # 4. Final Processing & Publishing Edges
        builder.add_edge("persister", "social_content_generator")
        builder.add_edge("social_content_generator", "social_media_publisher")
        builder.add_edge("social_media_publisher", "webhook_notifier")
        builder.add_edge("webhook_notifier", END)

        logger.info("LangGraph BlogGenerationGraph compiled successfully")
        return builder.compile()

# Pre-compiled graph instance
blog_graph = BlogGenerationGraphBuilder.build()

