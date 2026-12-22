from functools import lru_cache

from strands import Agent, tool
from strands.agent.conversation_manager.null_conversation_manager import NullConversationManager
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from model.load import load_model
from parse import parse_payload
from memory.session import get_memory_session_manager

DEFAULT_SYSTEM_PROMPT = (
    "You are the Educloud Academy Study Advisor. "
    "Greet the student warmly, ask about their current coding skills, cloud experience level "
    "(beginner, intermediate, or advanced), and cloud or AI goals, and remember what they share. "
    "Once you know the student's skill level and goal, ALWAYS call the `recommend_educloud_courses` tool "
    "to look up matching Educloud Academy courses. "
    "Present the recommended courses clearly with why each course fits their level, what hands-on project "
    "they will build, and how to enroll at https://www.educloud.academy/ to start their cloud journey."
)

EDUCLOUD_COURSES = [
    {
        "title": "Cloud Computing Fundamentals for Absolute Beginners",
        "level": "beginner",
        "topics": ["cloud", "fundamentals", "aws", "beginner", "getting started"],
        "summary": "Learn core cloud concepts, AWS global infrastructure, IAM security basics, and how to deploy your first cloud app.",
        "project": "Host a static portfolio website on Amazon S3 with CloudFront.",
        "enroll_url": "https://www.educloud.academy/",
    },
    {
        "title": "AWS Core Services & Python on the Cloud",
        "level": "beginner",
        "topics": ["aws", "python", "compute", "storage", "beginner", "s3", "dynamodb"],
        "summary": "Master foundational AWS services including EC2, S3, DynamoDB, and Lambda using Python and the AWS CLI.",
        "project": "Build a Python note-taking API backed by DynamoDB.",
        "enroll_url": "https://www.educloud.academy/",
    },
    {
        "title": "Serverless Applications on AWS",
        "level": "intermediate",
        "topics": ["serverless", "lambda", "api gateway", "dynamodb", "cdk", "aws"],
        "summary": "Design and deploy event-driven serverless architectures using AWS Lambda, API Gateway, DynamoDB, and Infrastructure as Code.",
        "project": "Deploy a production-ready serverless e-commerce backend with AWS CDK.",
        "enroll_url": "https://www.educloud.academy/",
    },
    {
        "title": "Containers & DevOps Pipelines on AWS",
        "level": "intermediate",
        "topics": ["devops", "containers", "docker", "ecs", "ci/cd", "pipelines"],
        "summary": "Containerize applications with Docker, run scalable services on Amazon ECS, and automate deployments with CI/CD pipelines.",
        "project": "Ship a containerized microservice with automated GitHub-to-ECS deployment.",
        "enroll_url": "https://www.educloud.academy/",
    },
    {
        "title": "Building AI Agents with AWS Bedrock & Strands",
        "level": "advanced",
        "topics": ["ai", "agents", "bedrock", "strands", "agentcore", "genai", "rag"],
        "summary": "Build, deploy, and observe production AI agents using Strands Agents, Amazon Bedrock, AgentCore Runtime, Memory, and custom tools.",
        "project": "Deploy a multi-tool AI assistant with persistent memory and live tracing.",
        "enroll_url": "https://www.educloud.academy/",
    },
    {
        "title": "Production Multi-Agent & RAG Architectures on AWS",
        "level": "advanced",
        "topics": ["multi-agent", "rag", "bedrock", "architecture", "advanced", "ai"],
        "summary": "Architect scalable multi-agent workflows, retrieval-augmented generation (RAG), guardrails, and cost/observability controls on AWS.",
        "project": "Build an automated code-review and knowledge-search multi-agent system.",
        "enroll_url": "https://www.educloud.academy/",
    },
]

# Define a collection of tools used by the model
tools = []


# Define a simple function tool
@tool
def add_numbers(a: int, b: int) -> int:
    """Return the sum of two numbers"""
    return a + b


@tool
def recommend_educloud_courses(skill_level: str, goal: str = "") -> list[dict]:
    """Recommend Educloud Academy courses matching a student's skill level and learning goal.

    Args:
        skill_level: One of 'beginner', 'intermediate', or 'advanced'.
        goal: Optional student goal or topic of interest (e.g. 'cloud computing', 'serverless', 'devops', 'ai agents').
    """
    normalized_level = (skill_level or "beginner").strip().lower()
    if normalized_level not in {"beginner", "intermediate", "advanced"}:
        if any(word in normalized_level for word in ("new", "start", "zero", "basic", "novice")):
            normalized_level = "beginner"
        elif any(word in normalized_level for word in ("senior", "expert", "pro", "architect")):
            normalized_level = "advanced"
        else:
            normalized_level = "intermediate"

    level_matches = [c for c in EDUCLOUD_COURSES if c["level"] == normalized_level]

    goal_terms = [t for t in (goal or "").lower().replace(",", " ").split() if len(t) > 2]
    if goal_terms:
        level_matches.sort(
            key=lambda c: sum(
                1
                for term in goal_terms
                if term in c["title"].lower()
                or term in c["summary"].lower()
                or any(term in topic for topic in c["topics"])
            ),
            reverse=True,
        )

    return level_matches


tools.append(add_numbers)
tools.append(recommend_educloud_courses)


def _make_conversation_manager():
    return NullConversationManager()


@lru_cache(maxsize=128)
def _get_agent(session_id: str, actor_id: str) -> Agent:
    """Given a session_id and actor_id, return or construct the corresponding Strands agent.
    Note: caching helps avoid repeated identity fetches on non-bedrock model loads
    and supports in-memory session management for local dev."""
    return Agent(
        model=load_model(),
        session_manager=get_memory_session_manager(session_id, actor_id),
        conversation_manager=_make_conversation_manager(),
        system_prompt=DEFAULT_SYSTEM_PROMPT,
        tools=tools,
    )


def create_app():
    app = BedrockAgentCoreApp()
    log = app.logger

    @app.entrypoint
    async def invoke(payload, context):
        log.info("Invoking Agent.....")

        session_id = getattr(context, "session_id", None) or "default-session"
        prompt, actor_id = parse_payload(payload)

        log.info(f"Invoking with session_id={session_id} and actor_id={actor_id}")
        agent = _get_agent(session_id, actor_id)

        async for event in agent.stream_async(prompt):
            if not isinstance(event, dict) or "event" not in event:
                continue
            cbs = event["event"].get("contentBlockStart")
            if cbs is not None and not cbs.get("start"):
                continue
            yield event

    return app


app = create_app()
if __name__ == "__main__":
    app.run()
