
import os
import logging
from typing import Any

import requests
from mcp.server.fastmcp import FastMCP


# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------

BASE_URL = "https://api.tavily.com/search"
TIMEOUT = 30

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("tavily-mcp")

mcp = FastMCP("tavily-search")


# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------

def get_api_key() -> str:
    """
    Read Tavily API key from the container environment.
    AWS ECS injects this value from Secrets Manager.
    """

    api_key = "tvly-437vzn-y95Onrk1yfFlodyuNGSUKGPO0VHN3hogHMQaIcO7Hs"

    if not api_key:
        raise RuntimeError(
            "TAVILY_API_KEY is missing from the container environment"
        )

    return api_key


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
