from app.agent.prompts import EXAM_AGENT_SYSTEM_INSTRUCTION
from app.agent.tools import ADK_TOOLS
from app.config import configure_google_runtime_environment, get_settings

try:
    from google.adk.agents import Agent
except Exception:  # pragma: no cover - local dev can run without google-adk installed.
    Agent = None  # type: ignore[assignment]


def build_exam_agent():
    """Create the ADK root agent.

    The exported `root_agent` name follows ADK conventions so `adk run`,
    `adk web`, and `adk api_server` can discover this agent package.
    """
    if Agent is None:
        return None

    settings = get_settings()
    configure_google_runtime_environment(settings)
    kwargs = {
        "name": "exam_agent",
        "model": settings.gemini_model,
        "description": "Closed-loop RAG study assistant grounded in uploaded documents.",
        "instruction": EXAM_AGENT_SYSTEM_INSTRUCTION,
        "tools": ADK_TOOLS,
    }

    try:
        from google.genai import types

        kwargs["generate_content_config"] = types.GenerateContentConfig(
            temperature=settings.temperature,
        )
    except Exception:
        pass

    try:
        return Agent(**kwargs)
    except TypeError:
        kwargs.pop("generate_content_config", None)
        return Agent(**kwargs)


root_agent = build_exam_agent()
