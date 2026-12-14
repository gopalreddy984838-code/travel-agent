"""Optional observability integrations. Failures never block travel planning."""
import logging
import os

logger = logging.getLogger(__name__)

def configure_observability(app=None) -> None:
    logfire_token = os.getenv("LOGFIRE_TOKEN")
    if logfire_token:
        try:
            import logfire
            logfire.configure(token=logfire_token, service_name=os.getenv("LOGFIRE_SERVICE_NAME", "travel-planning-ai"), send_to_logfire=True)
            if app is not None:
                logfire.instrument_fastapi(app)
            logger.info("Logfire instrumentation enabled")
        except Exception:
            logger.exception("Logfire initialization failed; continuing without it")

def langfuse_handler(user_id: str, session_id: str):
    """Return a LangChain callback handler when configured; otherwise None."""
    if not (os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY")):
        return None
    try:
        from langfuse.langchain import CallbackHandler
        return CallbackHandler()
    except Exception:
        logger.exception("Langfuse callback initialization failed; continuing without it")
        return None

def flush_observability() -> None:
    try:
        from langfuse import get_client
        get_client().flush()
    except Exception:
        pass
