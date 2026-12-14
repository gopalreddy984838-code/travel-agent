
import os
import logging
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP


# ============================================================
# Configuration
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

AVIATION_STACK_API_KEY = os.getenv("AVIATION_STACK_API_KEY")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

AVIATION_BASE_URL = "https://api.aviationstack.com/v1"
OPENWEATHER_BASE_URL = "https://api.openweathermap.org/data/2.5"
TAVILY_BASE_URL = "https://api.tavily.com"

REQUEST_TIMEOUT = 30


# ============================================================
# Logging
# IMPORTANT: Use stderr, never stdout for STDIO MCP servers.
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger("travel-mcp-server")


# ============================================================
# MCP Server
# ============================================================

mcp = FastMCP("travel-planning-mcp")


# ============================================================
# Shared API Helpers
# ============================================================

def validate_api_key(key: str | None, name: str) -> str:
    if not key:
        raise ValueError(f"{name} is missing from .env")
    return key


def make_get_request(
    url: str,
    params: dict[str, Any],
) -> dict[str, Any]:

    response = requests.get(
        url,
        params=params,
        timeout=REQUEST_TIMEOUT,
    )

    response.raise_for_status()

    result = response.json()

    if "error" in result:
        raise RuntimeError(str(result["error"]))

    return result


# ============================================================
# AVIATIONSTACK TOOLS
# ============================================================

@mcp.tool()
def search_flights(
    limit: int = 10,
    offset: int = 0,
) -> dict[str, Any]:
    """
    Search current flight information using AviationStack.

    Args:
        limit: Maximum number of flights.
        offset: Pagination offset.
    """

    api_key = validate_api_key(
        AVIATION_STACK_API_KEY,
        "AVIATION_STACK_API_KEY",
    )

    logger.info("Searching flights")

    return make_get_request(
        f"{AVIATION_BASE_URL}/flights",
        {
            "access_key": api_key,
            "limit": limit,
            "offset": offset,
        },
    )


@mcp.tool()
def list_airports(
    search: str = "",
    limit: int = 10,
) -> dict[str, Any]:
    """
    Search airports by airport name, city or airport code.

    Args:
        search: Airport search term.
        limit: Maximum number of results.
    """

    api_key = validate_api_key(
        AVIATION_STACK_API_KEY,
        "AVIATION_STACK_API_KEY",
    )

    logger.info("Searching airports: %s", search)

    params = {
        "access_key": api_key,
        "limit": limit,
    }

    if search:
        params["search"] = search

    return make_get_request(
        f"{AVIATION_BASE_URL}/airports",
        params,
    )


# ============================================================
# OPENWEATHERMAP TOOLS
# ============================================================

@mcp.tool()
def get_current_weather(city: str) -> dict[str, Any]:
    """
    Get current weather conditions for a city.

    Args:
        city: City name, for example Bangalore.
    """

    api_key = validate_api_key(
        OPENWEATHER_API_KEY,
        "OPENWEATHER_API_KEY",
    )

    logger.info("Getting current weather for %s", city)

    return make_get_request(
        f"{OPENWEATHER_BASE_URL}/weather",
        {
            "q": city,
            "appid": api_key,
            "units": "metric",
        },
    )


@mcp.tool()
def get_weather_forecast(city: str) -> dict[str, Any]:
    """
    Get weather forecast for a city.

    Args:
        city: City name, for example Mumbai.
    """

    api_key = validate_api_key(
        OPENWEATHER_API_KEY,
        "OPENWEATHER_API_KEY",
    )

    logger.info("Getting weather forecast for %s", city)

    return make_get_request(
        f"{OPENWEATHER_BASE_URL}/forecast",
        {
            "q": city,
            "appid": api_key,
            "units": "metric",
        },
    )


# ============================================================
# TAVILY SEARCH TOOL
# ============================================================

@mcp.tool()
def tavily_search(
    query: str,
    max_results: int = 5,
) -> dict[str, Any]:
    """
    Search the web using Tavily.

    Useful for travel research, tourist attractions,
    hotels, restaurants, local information and travel news.

    Args:
        query: Search query.
        max_results: Maximum number of search results.
    """

    api_key = validate_api_key(
        TAVILY_API_KEY,
        "TAVILY_API_KEY",
    )

    logger.info("Tavily search: %s", query)

    response = requests.post(
        f"{TAVILY_BASE_URL}/search",
        json={
            "api_key": api_key,
            "query": query,
            "search_depth": "basic",
            "max_results": max_results,
            "include_answer": True,
        },
        timeout=REQUEST_TIMEOUT,
    )

    response.raise_for_status()

    result = response.json()

    if result.get("error"):
        raise RuntimeError(str(result["error"]))

    return result


# ============================================================
# Server Entry Point
# ============================================================

if __name__ == "__main__":
    logger.info("Starting Travel Planning MCP Server")

    mcp.run(transport="stdio")
