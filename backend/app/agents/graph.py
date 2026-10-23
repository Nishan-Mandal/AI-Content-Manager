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
from app.agents.nodes.seo_critic_agent import SEOCriticNode
from app.agents.nodes.persister_agent import PersisterNode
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
            logger.warning("[GraphRouter] No review audit present. Bypassing to SEO/Persister.")
            return "proceed_to_seo"

        if audit.passed_auto_review:
            logger.info(f"[GraphRouter] Quality approved (Score: {audit.overall_score}/10). Proceeding to SEO.")
            return "proceed_to_seo"

        if iteration >= 2:
            logger.warning(f"[GraphRouter] Circuit Breaker reached (iteration {iteration}). Finalizing best draft.")
            return "proceed_to_seo"

        logger.info(f"[GraphRouter] Score {audit.overall_score}/10 < 8.5. Routing to Surgical Refiner.")
        return "refine_draft"

    @classmethod
    def build(cls):
        builder = StateGraph(BlogState)

        # Retry policy for LLM and network operations (3 attempts with exponential backoff)
        llm_retry_policy = RetryPolicy(
            max_attempts=3,
            initial_interval=1.0,
            backoff_factor=2.0,
            jitter=True
        )

        # 1. Register Active Nodes with Retry Policies
        builder.add_node("context_loader", ContextLoaderNode())
        builder.add_node("topic_discovery", TopicDiscoveryNode(), retry_policy=llm_retry_policy)
        builder.add_node("research_agent", ResearchAgentNode(), retry_policy=llm_retry_policy)
        builder.add_node("outline_architect", OutlineArchitectNode(), retry_policy=llm_retry_policy)
        builder.add_node("image_agent", ImageAgentNode(), retry_policy=llm_retry_policy)
        builder.add_node("section_writer", SectionWriterNode(), retry_policy=llm_retry_policy)
        builder.add_node("auto_reviewer", AutoReviewerNode(), retry_policy=llm_retry_policy)
        builder.add_node("refiner_agent", RefinerAgentNode(), retry_policy=llm_retry_policy)
        builder.add_node("seo_critic", SEOCriticNode(), retry_policy=llm_retry_policy)
        builder.add_node("persister", PersisterNode(), retry_policy=llm_retry_policy)
        builder.add_node("webhook_notifier", WebhookNotifierNode())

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
                "proceed_to_seo": "seo_critic",
                "refine_draft": "refiner_agent"
            }
        )
        builder.add_edge("refiner_agent", "auto_reviewer")

        # 4. Final Processing & Publishing Edges
        builder.add_edge("seo_critic", "persister")
        builder.add_edge("persister", "webhook_notifier")
        builder.add_edge("webhook_notifier", END)

        logger.info("LangGraph BlogGenerationGraph compiled successfully")
        return builder.compile()

# Pre-compiled graph instance
blog_graph = BlogGenerationGraphBuilder.build()

