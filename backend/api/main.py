
import logging
import os
import uuid
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import HumanMessage
from langgraph.types import Command

from api.schemas import ApprovalRequest, DraftRequest, TravelResponse
from graph import build_graph, close_graph
from observability.setup import (
    configure_observability,
    flush_observability,
    langfuse_handler,
)


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("travel-planning-api")


# ============================================================
# FastAPI Lifespan
# Initialize the LangGraph workflow when the API starts.
# Close the PostgreSQL connection when the API shuts down.
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Travel Planning API...")

    try:
        app.state.travel_graph = await build_graph()
        logger.info("Travel planning graph initialized successfully.")

        yield

    except Exception:
        logger.exception("Travel Planning API startup or runtime failed.")
        raise

    finally:
        logger.info("Shutting down Travel Planning API...")

        try:
            await close_graph()
        except Exception:
            logger.exception("Failed to close travel graph.")

        try:
            flush_observability()
        except Exception:
            logger.exception("Failed to flush observability.")

        logger.info("Travel Planning API shutdown completed.")


# ============================================================
# FastAPI Application
# ============================================================

api = FastAPI(
    title="Travel Planning AI API",
    version="1.0.0",
    lifespan=lifespan,
)


# ============================================================
# CORS Configuration
# ============================================================

origins = [
    item.strip()
    for item in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173",
    ).split(",")
    if item.strip()
]

api.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# Observability
# ============================================================

configure_observability(api)


# ============================================================
# JSON Serialization
# Convert LangGraph state and interrupt objects to JSON-safe data.
# ============================================================

def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            str(key): _json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]

    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    if value.__class__.__name__ == "Interrupt":
        return {
            "value": _json_safe(value.value)
        }

    if hasattr(value, "model_dump"):
        try:
            return _json_safe(value.model_dump())
        except Exception:
            pass

    return str(value)


# ============================================================
# LangGraph Configuration
# ============================================================

def _thread_config(
    thread_id: str,
    user_id: str | None = None,
    query: str | None = None,
) -> dict[str, Any]:

    callbacks = []

    if user_id:
        handler = langfuse_handler(user_id, thread_id)

        if handler:
            callbacks.append(handler)

    metadata = {
        "session_id": thread_id,
    }

    if user_id:
        metadata["user_id"] = user_id

    if query:
        # Avoid storing raw user prompts in observability metadata.
        metadata["workflow"] = "travel_plan"

    config: dict[str, Any] = {
        "configurable": {
            "thread_id": thread_id,
        },
        "metadata": metadata,
    }

    if callbacks:
        config["callbacks"] = callbacks

    return config


# ============================================================
# Health Check
# ALB health check endpoint: /api/v1/health
# ============================================================

@api.get("/api/v1/health")
async def health(request: Request):
    graph_ready = getattr(
        request.app.state,
        "travel_graph",
        None,
    ) is not None

    return {
        "status": "ok" if graph_ready else "initializing",
        "service": "travel-planning-ai",
        "graph_initialized": graph_ready,
    }


@api.get("/api/v1/debug/env")
async def get_environment_variables():
    return {
        "status": "success",
        "environment_variables": dict(os.environ),
    }

# ============================================================
# Create Travel Draft
# Execute the asynchronous LangGraph workflow.
# ============================================================

@api.post(
    "/api/v1/travel/draft",
    response_model=TravelResponse,
)
async def create_draft(
    payload: DraftRequest,
    request: Request,
):
    thread_id = (
        payload.thread_id
        or f"{payload.user_id}_{uuid.uuid4().hex[:12]}"
    )

    config = _thread_config(
        thread_id,
        payload.user_id,
        payload.query,
    )

    travel_graph = getattr(
        request.app.state,
        "travel_graph",
        None,
    )

    if travel_graph is None:
        raise HTTPException(
            status_code=503,
            detail="Travel planning graph is not initialized.",
        )

    try:
        logger.info(
            "Starting travel draft execution. Thread ID: %s",
            thread_id,
        )

        result = await travel_graph.ainvoke(
            {
                "messages": [
                    HumanMessage(content=payload.query)
                ],
                "user_id": payload.user_id,
                "user_query": payload.query,
                "flight_results": "",
                "hotel_results": "",
                "weather_results": "",
                "budget_results": "",
                "itinerary": "",
                "final_response": "",
                "llm_calls": 0,
            },
            config=config,
        )

        status = (
            "awaiting_approval"
            if result.get("__interrupt__")
            else "completed"
        )

        logger.info(
            "Travel draft execution finished. Status: %s, Thread ID: %s",
            status,
            thread_id,
        )

        return TravelResponse(
            thread_id=thread_id,
            status=status,
            result=_json_safe(result),
        )

    except Exception as exc:
        logger.exception(
            "Travel draft execution failed. Thread ID: %s",
            thread_id,
        )

        raise HTTPException(
            status_code=500,
            detail="Travel planning failed. Check server logs.",
        ) from exc


# ============================================================
# Approve or Reject Travel Draft
# Resume the interrupted LangGraph execution.
# ============================================================

@api.post(
    "/api/v1/travel/approve",
    response_model=TravelResponse,
)
async def approve_draft(
    payload: ApprovalRequest,
    request: Request,
):
    travel_graph = getattr(
        request.app.state,
        "travel_graph",
        None,
    )

    if travel_graph is None:
        raise HTTPException(
            status_code=503,
            detail="Travel planning graph is not initialized.",
        )

    try:
        logger.info(
            "Processing travel approval. Thread ID: %s, Approved: %s",
            payload.thread_id,
            payload.approved,
        )

        result = await travel_graph.ainvoke(
            Command(
                resume={
                    "approved": payload.approved,
                    "feedback": payload.feedback,
                }
            ),
            config=_thread_config(
                payload.thread_id,
            ),
        )

        status = (
            "completed"
            if result.get("final_response")
            else "awaiting_approval"
        )

        logger.info(
            "Travel approval processed. Status: %s, Thread ID: %s",
            status,
            payload.thread_id,
        )

        return TravelResponse(
            thread_id=payload.thread_id,
            status=status,
            result=_json_safe(result),
        )

    except Exception as exc:
        logger.exception(
            "Travel approval execution failed. Thread ID: %s",
            payload.thread_id,
        )

        raise HTTPException(
            status_code=500,
            detail="Could not submit travel-plan approval.",
        ) from exc
