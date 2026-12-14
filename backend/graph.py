
import psycopg
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, START, StateGraph

from agents import (
    budget_agent,
    final_response_agent,
    flight_agent,
    hotel_agent,
    human_approval_agent,
    itinerary_agent,
    supervisor_agent,
    weather_agent,
)
from config import DATABASE_URL
from state import TravelState


AGENT_ORDER = [
    "flight_agent",
    "hotel_agent",
    "weather_agent",
    "budget_agent",
    "itinerary_agent",
]

ROUTE_MAP = {
    "flight_agent": "flight_agent",
    "hotel_agent": "hotel_agent",
    "weather_agent": "weather_agent",
    "budget_agent": "budget_agent",
    "itinerary_agent": "itinerary_agent",
}

# Keep the PostgreSQL connection alive while the graph is running.
_db_connection = None
app = None


def _selected_agents(state: TravelState) -> list[str]:
    selected = state.get("selected_agents") or []

    return [
        agent
        for agent in AGENT_ORDER
        if agent in selected
    ]


def route_from_supervisor(state: TravelState) -> str:
    selected = _selected_agents(state)

    return selected[0] if selected else "itinerary_agent"


def route_after_agent(current_agent: str):
    def route(state: TravelState) -> str:
        selected = _selected_agents(state)
        current_index = AGENT_ORDER.index(current_agent)

        for next_agent in AGENT_ORDER[current_index + 1:]:
            if next_agent in selected:
                return next_agent

        return "itinerary_agent"

    return route


def create_workflow():
    graph = StateGraph(TravelState)

    # Register agents
    graph.add_node("supervisor", supervisor_agent)
    graph.add_node("flight_agent", flight_agent)
    graph.add_node("hotel_agent", hotel_agent)
    graph.add_node("weather_agent", weather_agent)
    graph.add_node("budget_agent", budget_agent)
    graph.add_node("itinerary_agent", itinerary_agent)
    graph.add_node("human_approval", human_approval_agent)
    graph.add_node("final_response", final_response_agent)

    # Graph entry
    graph.add_edge(START, "supervisor")

    # Agent routing
    graph.add_conditional_edges(
        "supervisor",
        route_from_supervisor,
        ROUTE_MAP,
    )

    graph.add_conditional_edges(
        "flight_agent",
        route_after_agent("flight_agent"),
        ROUTE_MAP,
    )

    graph.add_conditional_edges(
        "hotel_agent",
        route_after_agent("hotel_agent"),
        ROUTE_MAP,
    )

    graph.add_conditional_edges(
        "weather_agent",
        route_after_agent("weather_agent"),
        ROUTE_MAP,
    )

    graph.add_conditional_edges(
        "budget_agent",
        route_after_agent("budget_agent"),
        ROUTE_MAP,
    )

    # Itinerary and approval workflow
    graph.add_edge("itinerary_agent", "human_approval")
    graph.add_edge("human_approval", "final_response")
    graph.add_edge("final_response", END)

    return graph


async def build_graph():
    global _db_connection, app

    workflow = create_workflow()

    if DATABASE_URL:
        # Create an asynchronous PostgreSQL connection
        _db_connection = await psycopg.AsyncConnection.connect(
            DATABASE_URL,
            autocommit=True,
        )

        # Initialize asynchronous checkpointing
        checkpointer = AsyncPostgresSaver(_db_connection)
        await checkpointer.setup()

        app = workflow.compile(
            checkpointer=checkpointer,
        )

        print("PostgreSQL async checkpointer initialized.")

    else:
        # In-memory execution without PostgreSQL
        app = workflow.compile()

        print("Graph initialized without PostgreSQL checkpointing.")

    return app


async def close_graph():
    global _db_connection, app

    if _db_connection is not None:
        await _db_connection.close()
        _db_connection = None

        print("PostgreSQL connection closed.")

    app = None
