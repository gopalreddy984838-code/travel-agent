
import logging
import os
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP


# ============================================================
# Configuration
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

AVIATION_STACK_API_KEY = os.getenv("AVIATION_STACK_API_KEY")

AVIATION_BASE_URL = "https://api.aviationstack.com/v1"

REQUEST_TIMEOUT = 30


# ============================================================
# Logging
# IMPORTANT: STDIO MCP uses stdout for protocol messages.
# Configure logging to stderr.
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger("aviation-mcp-server")


# ============================================================
# MCP Server
# ============================================================

mcp = FastMCP("aviationstack")


# ============================================================
# API Key Validation
# ============================================================

def get_api_key() -> str:

    if not AVIATION_STACK_API_KEY:
        raise ValueError(
            "AVIATION_STACK_API_KEY is missing from .env"
        )

    return AVIATION_STACK_API_KEY


# ============================================================
# AviationStack API Request
# ============================================================

def aviation_request(
    endpoint: str,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Send requests to AviationStack API.

    Raises descriptive exceptions for API failures.
    """

    request_params = {
        **(params or {}),
        "access_key": get_api_key(),
    }

    response = requests.get(
        f"{AVIATION_BASE_URL}/{endpoint}",
        params=request_params,
        timeout=REQUEST_TIMEOUT,
    )

    try:
        data = response.json()
    except ValueError:
        data = {
            "message": response.text
        }

    if not response.ok:

        error_details = data.get("error", data)

        raise requests.exceptions.HTTPError(
            f"AviationStack HTTP {response.status_code}: "
            f"{error_details}",
            response=response,
        )

    if data.get("error"):
        raise RuntimeError(
            f"AviationStack API error: {data['error']}"
        )

    return data


# ============================================================
# Common Exception Handler
# ============================================================

def handle_aviation_error(
    error: Exception,
    service: str,
) -> dict[str, Any]:
    """
    Handle API errors and return a predictable response.
    """

    logger.exception(
        "%s request failed",
        service,
    )

    if isinstance(error, ValueError) and not isinstance(
        error, requests.exceptions.RequestException
    ):
        message = str(error)

    elif isinstance(error, requests.exceptions.Timeout):

        message = (
            f"{service} service timed out. "
            "Please try again later."
        )

    elif isinstance(error, requests.exceptions.HTTPError):

        status_code = (
            error.response.status_code
            if error.response is not None
            else None
        )

        if status_code == 403:
            message = (
                f"{service} data access is restricted by your "
                "AviationStack subscription plan."
            )

        elif status_code == 401:
            message = (
                "AviationStack authentication failed. "
                "Please check your API key."
            )

        elif status_code == 429:
            message = (
                "AviationStack API rate limit exceeded. "
                "Please try again later."
            )

        else:
            message = (
                f"{service} data is unavailable right now."
            )

    elif isinstance(error, requests.exceptions.RequestException):

        message = (
            f"{service} service is temporarily unavailable."
        )

    else:

        message = (
            f"{service} data is unavailable right now."
        )

    return {
        "status": "error",
        "message": message,
        "data": [],
    }


# ============================================================
# AVIATIONSTACK TOOL 1: FLIGHT SEARCH
# ============================================================

@mcp.tool()
def search_flights(
    limit: int = 10,
    offset: int = 0,
    dep_iata: str = "",
    arr_iata: str = "",
) -> dict[str, Any]:
    """
    Search flights using AviationStack.

    Args:
        limit: Maximum number of flight records.
        offset: Pagination offset.
        dep_iata: Departure airport IATA code.
        arr_iata: Arrival airport IATA code.
    """

    try:

        logger.info(
            "Searching flights | departure=%s | arrival=%s",
            dep_iata,
            arr_iata,
        )

        params: dict[str, Any] = {
            "limit": limit,
            "offset": offset,
        }

        if dep_iata:
            params["dep_iata"] = dep_iata

        if arr_iata:
            params["arr_iata"] = arr_iata

        result = aviation_request(
            "flights",
            params,
        )

        flights = result.get("data", [])

        if not flights:

            return {
                "status": "no_data",
                "message": "No flight data available right now.",
                "data": [],
            }

        return {
            "status": "success",
            "message": f"Found {len(flights)} flight records.",
            "data": flights,
        }

    except Exception as error:

        return handle_aviation_error(
            error,
            "Flight",
        )


# ============================================================
# AVIATIONSTACK TOOL 2: AIRPORT SEARCH
# ============================================================

@mcp.tool()
def list_airports(
    search: str = "",
    limit: int = 10,
    offset: int = 0,
) -> dict[str, Any]:
    """
    Search airports using AviationStack.

    Args:
        search: Airport name or search keyword.
        limit: Maximum number of airports.
        offset: Pagination offset.
    """

    try:

        logger.info(
            "Searching airports: %s",
            search,
        )

        params: dict[str, Any] = {
            "limit": limit,
            "offset": offset,
        }

        if search:
            params["search"] = search

        result = aviation_request(
            "airports",
            params,
        )

        airports = result.get("data", [])

        if not airports:

            return {
                "status": "no_data",
                "message": "No airport data available right now.",
                "data": [],
            }

        return {
            "status": "success",
            "message": f"Found {len(airports)} airports.",
            "data": airports,
        }

    except Exception as error:

        return handle_aviation_error(
            error,
            "Airport",
        )


# ============================================================
# AVIATIONSTACK TOOL 3: AIRLINE SEARCH
# ============================================================

@mcp.tool()
def list_airlines(
    search: str = "",
    limit: int = 10,
    offset: int = 0,
) -> dict[str, Any]:
    """
    Search airlines using AviationStack.

    Args:
        search: Airline name or search keyword.
        limit: Maximum number of airlines.
        offset: Pagination offset.
    """

    try:

        logger.info(
            "Searching airlines: %s",
            search,
        )

        params: dict[str, Any] = {
            "limit": limit,
            "offset": offset,
        }

        if search:
            params["search"] = search

        result = aviation_request(
            "airlines",
            params,
        )

        airlines = result.get("data", [])

        if not airlines:

            return {
                "status": "no_data",
                "message": "No airline data available right now.",
                "data": [],
            }

        return {
            "status": "success",
            "message": f"Found {len(airlines)} airlines.",
            "data": airlines,
        }

    except Exception as error:

        return handle_aviation_error(
            error,
            "Airline",
        )


# ============================================================
# Server Entry Point
# ============================================================

if __name__ == "__main__":

    logger.info(
        "Starting AviationStack MCP Server..."
    )

    mcp.run(
        transport="stdio"
    )
