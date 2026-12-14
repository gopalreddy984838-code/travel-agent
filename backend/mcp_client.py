
import asyncio
import sys
import json
from pathlib import Path
from typing import Any, Callable

from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
SERVER_DIR = BASE_DIR / "mcp_servers"

load_dotenv(BASE_DIR / ".env")


# ============================================================
# MULTI MCP SERVER CLIENT
# ============================================================

client = MultiServerMCPClient(
    {
        "aviationstack": {
            "transport": "stdio",
            "command": sys.executable,
            "args": [
                "-u",
                str(SERVER_DIR / "aviation_mcp_server.py"),
            ],
        },

        "weather": {
            "transport": "stdio",
            "command": sys.executable,
            "args": [
                "-u",
                str(SERVER_DIR / "weather_mcp_server.py"),
            ],
        },

        "tavily": {
            "transport": "stdio",
            "command": sys.executable,
            "args": [
                "-u",
                str(SERVER_DIR / "tavily_mcp_server.py"),
            ],
        },
    }
)


# ============================================================
# MCP TOOLS CACHE
# ============================================================

_tools_cache = None


async def get_tools():
    """
    Load MCP tools once and cache them.
    """

    global _tools_cache

    if _tools_cache is None:

        try:
            _tools_cache = await client.get_tools()

            print(
                f"\nSuccessfully loaded {len(_tools_cache)} MCP tools."
            )

        except Exception as e:

            print("\n========== FULL ERROR ==========")
            print(type(e))
            print(repr(e))

            if hasattr(e, "exceptions"):

                print("\nSUB EXCEPTIONS:")

                for i, sub in enumerate(e.exceptions):

                    print(f"\n--- Exception {i + 1} ---")
                    print(type(sub))
                    print(repr(sub))

            raise

    return _tools_cache


# ============================================================
# GENERIC MCP TOOL CALLER
# ============================================================

async def call_tool(
    tool_name: str,
    args: dict[str, Any] | None = None,
):
    """
    Execute an MCP tool by name.
    """

    tools = await get_tools()

    tool = next(
        (
            tool
            for tool in tools
            if tool.name == tool_name
        ),
        None,
    )

    if tool is None:

        available_tools = [
            tool.name for tool in tools
        ]

        raise ValueError(
            f"Tool '{tool_name}' not found. "
            f"Available tools: {available_tools}"
        )

    return await tool.ainvoke(args or {})


# ============================================================
# AVIATIONSTACK WRAPPERS
# ============================================================

async def search_flights(
    limit: int = 10,
    offset: int = 0,
    dep_iata: str = "",
    arr_iata: str = "",
):
    return await call_tool(
        "search_flights",
        {
            "limit": limit,
            "offset": offset,
            "dep_iata": dep_iata,
            "arr_iata": arr_iata,
        },
    )


async def list_airports(
    search: str = "",
    limit: int = 10,
):
    return await call_tool(
        "list_airports",
        {
            "search": search,
            "limit": limit,
            "offset": 0,
        },
    )


async def list_airlines(
    search: str = "",
    limit: int = 10,
):
    return await call_tool(
        "list_airlines",
        {
            "search": search,
            "limit": limit,
            "offset": 0,
        },
    )


# ============================================================
# OPENWEATHERMAP WRAPPERS
# ============================================================

async def current_weather(city: str):
    return await call_tool(
        "get_current_weather",
        {
            "city": city,
        },
    )


async def forecast(city: str):
    return await call_tool(
        "get_weather_forecast",
        {
            "city": city,
        },
    )


# ============================================================
# TAVILY WRAPPER
# ============================================================

async def tavily_search(
    query: str,
    max_results: int = 5,
):
    return await call_tool(
        "tavily_search",
        {
            "query": query,
            "max_results": max_results,
        },
    )


# ============================================================
# TEST EXECUTION HELPER
# ============================================================

test_results = []


async def test_tool(
    tool_name: str,
    function: Callable,
    **kwargs,
):
    """
    Execute one MCP wrapper and record its test result.
    """

    print("\n" + "=" * 70)
    print(f"TESTING: {tool_name}")
    print("=" * 70)

    print("Input:")
    print(json.dumps(kwargs, indent=4))

    try:

        result = await function(**kwargs)

        print("\nOutput:")

        if isinstance(result, (dict, list)):
            print(
                json.dumps(
                    result,
                    indent=4,
                    default=str,
                )
            )
        else:
            print(result)

        test_results.append(
            {
                "tool": tool_name,
                "status": "SUCCESS",
                "error": None,
            }
        )

        print(f"\n{tool_name}: SUCCESS")

        return result

    except Exception as error:

        print(f"\n{tool_name}: FAILED")
        print(f"Error type: {type(error).__name__}")
        print(f"Error: {error}")

        test_results.append(
            {
                "tool": tool_name,
                "status": "FAILED",
                "error": str(error),
            }
        )

        return None


# ============================================================
# MAIN: TEST ALL MCP TOOLS
# ============================================================

async def main():

    print("\n")
    print("#" * 70)
    print("          TRAVEL PLANNING - MCP SERVER TEST")
    print("#" * 70)

    # --------------------------------------------------------
    # 1. Connect to MCP servers
    # --------------------------------------------------------

    print("\nConnecting to MCP servers...")

    try:

        tools = await get_tools()

    except Exception as error:

        print("\nMCP CONNECTION FAILED")
        print(error)
        return

    available_tools = {
        tool.name for tool in tools
    }

    print("\nConnected MCP tools:")

    for tool in tools:
        print(f"  [OK] {tool.name}")

    print(f"\nTotal discovered tools: {len(tools)}")

    # --------------------------------------------------------
    # 2. AviationStack tests
    # --------------------------------------------------------

    aviation_tests = [
        (
            "search_flights",
            search_flights,
            {
                "limit": 5,
                "offset": 0,
                "dep_iata": "JFK",
                "arr_iata": "LHR",
            },
        ),
        (
            "list_airports",
            list_airports,
            {
                "search": "New York",
                "limit": 5,
            },
        ),
        (
            "list_airlines",
            list_airlines,
            {
                "search": "Emirates",
                "limit": 5,
            },
        ),
    ]

    print("\n" + "#" * 70)
    print("AVIATIONSTACK TESTS")
    print("#" * 70)

    for tool_name, function, kwargs in aviation_tests:

        if tool_name not in available_tools:

            print(
                f"\nSKIPPED: {tool_name} "
                "- Tool not registered on MCP server."
            )

            test_results.append(
                {
                    "tool": tool_name,
                    "status": "SKIPPED",
                    "error": "Tool not registered",
                }
            )

            continue

        await test_tool(
            tool_name,
            function,
            **kwargs,
        )

    # --------------------------------------------------------
    # 3. OpenWeatherMap tests
    # --------------------------------------------------------

    weather_tests = [
        (
            "get_current_weather",
            current_weather,
            {
                "city": "Bangalore",
            },
        ),
        (
            "get_weather_forecast",
            forecast,
            {
                "city": "Mumbai",
            },
        ),
    ]

    print("\n" + "#" * 70)
    print("OPENWEATHERMAP TESTS")
    print("#" * 70)

    for tool_name, function, kwargs in weather_tests:

        if tool_name not in available_tools:

            print(f"\nSKIPPED: {tool_name} - Tool not registered.")

            test_results.append(
                {
                    "tool": tool_name,
                    "status": "SKIPPED",
                    "error": "Tool not registered",
                }
            )

            continue

        await test_tool(
            tool_name,
            function,
            **kwargs,
        )

    # --------------------------------------------------------
    # 4. Tavily tests
    # --------------------------------------------------------

    print("\n" + "#" * 70)
    print("TAVILY TESTS")
    print("#" * 70)

    if "tavily_search" in available_tools:

        await test_tool(
            "tavily_search",
            tavily_search,
            query="Best tourist attractions in Goa",
            max_results=5,
        )

    else:

        print("\nSKIPPED: tavily_search - Tool not registered.")

        test_results.append(
            {
                "tool": "tavily_search",
                "status": "SKIPPED",
                "error": "Tool not registered",
            }
        )

    # --------------------------------------------------------
    # 5. Final test summary
    # --------------------------------------------------------

    print("\n\n")
    print("#" * 70)
    print("                 MCP TEST SUMMARY")
    print("#" * 70)

    success_count = sum(
        1 for result in test_results
        if result["status"] == "SUCCESS"
    )

    failed_count = sum(
        1 for result in test_results
        if result["status"] == "FAILED"
    )

    skipped_count = sum(
        1 for result in test_results
        if result["status"] == "SKIPPED"
    )

    for result in test_results:

        print(
            f"{result['tool']:<25} "
            f"{result['status']}"
        )

        if result["error"]:
            print(f"  Reason: {result['error']}")

    print("\n" + "-" * 70)

    print(f"Total tests: {len(test_results)}")
    print(f"Successful:  {success_count}")
    print(f"Failed:      {failed_count}")
    print(f"Skipped:     {skipped_count}")

    print("-" * 70)
    print("\nMCP TEST EXECUTION COMPLETED.")


# ============================================================
# APPLICATION ENTRY POINT
# ============================================================

if __name__ == "__main__":

    asyncio.run(main())
