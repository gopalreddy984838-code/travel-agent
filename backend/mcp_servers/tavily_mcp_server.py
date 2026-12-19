
import os
import logging
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP


# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

API_KEY = "tvly-437vzn-y95Onrk1yfFlodyuNGSUKGPO0VHN3hogHMQaIcO7Hs"

BASE_URL = "https://api.tavily.com/search"
TIMEOUT = 30

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("tavily-mcp")

mcp = FastMCP("tavily-search")


# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------

def get_api_key() -> str:
    if not API_KEY:
        raise ValueError("TAVILY_API_KEY missing from .env")
    return API_KEY


# ------------------------------------------------------------
# MCP Tools
# ------------------------------------------------------------

@mcp.tool()
def tavily_search(
    query: str,
    max_results: int = 5,
    search_depth: str = "basic",
) -> dict[str, Any]:
    """
    Search the web using Tavily.

    Useful for travel research, destination information,
    tourist attractions, hotels, restaurants and travel news.

    Args:
        query: Search query.
        max_results: Maximum number of results.
        search_depth: Search depth, basic or advanced.
    """

    if search_depth not in {"basic", "advanced"}:
        raise ValueError("search_depth must be basic or advanced")

    logger.info("Tavily search: %s", query)

    response = requests.post(
        BASE_URL,
        json={
            "api_key": get_api_key(),
            "query": query,
            "max_results": max_results,
            "search_depth": search_depth,
            "include_answer": True,
        },
        timeout=TIMEOUT,
    )

    response.raise_for_status()

    data = response.json()

    if data.get("error"):
        raise RuntimeError(str(data["error"]))

    return data


# ------------------------------------------------------------
# Server Entry Point
# ------------------------------------------------------------

if __name__ == "__main__":
    logger.info("Starting Tavily MCP server")
    mcp.run(transport="stdio")
