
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

API_KEY = "6b8112248929ce535f7bedfd2f0c683c"

BASE_URL = "https://api.openweathermap.org/data/2.5"
TIMEOUT = 30

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("weather-mcp")

mcp = FastMCP("openweathermap")


# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------

def get_api_key() -> str:
    if not API_KEY:
        raise ValueError("OPENWEATHER_API_KEY missing from .env")
    return API_KEY


def weather_request(
    endpoint: str,
    params: dict[str, Any],
) -> dict[str, Any]:

    response = requests.get(
        f"{BASE_URL}/{endpoint}",
        params={
            **params,
            "appid": get_api_key(),
            "units": "metric",
        },
        timeout=TIMEOUT,
    )

    response.raise_for_status()

    return response.json()


# ------------------------------------------------------------
# MCP Tools
# ------------------------------------------------------------

@mcp.tool()
def get_current_weather(city: str) -> dict[str, Any]:
    """
    Get current weather conditions for a city.

    Args:
        city: City name, such as Bangalore or Mumbai.
    """

    logger.info("Getting current weather: %s", city)

    return weather_request(
        "weather",
        {"q": city},
    )


@mcp.tool()
def get_weather_forecast(city: str) -> dict[str, Any]:
    """
    Get five-day weather forecast for a city.

    Forecast data is generally provided in three-hour intervals.

    Args:
        city: City name, such as Goa or Delhi.
    """

    logger.info("Getting weather forecast: %s", city)

    return weather_request(
        "forecast",
        {"q": city},
    )


# ------------------------------------------------------------
# Server Entry Point
# ------------------------------------------------------------

if __name__ == "__main__":
    logger.info("Starting OpenWeatherMap MCP server")
    mcp.run(transport="stdio")
