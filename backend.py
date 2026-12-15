
import os
import uuid
import operator
import threading

import certifi
import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from dotenv import load_dotenv
from typing import TypedDict, Annotated

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver

from langchain_core.messages import (
    AnyMessage,
    HumanMessage,
    AIMessage,
    SystemMessage,
)

from langchain_groq import ChatGroq

from tools.tavily_tool import tavily_search
from tools.flight_tool import search_flights


# =====================================================
# ENVIRONMENT
# =====================================================

load_dotenv()

os.environ.setdefault("SSL_CERT_FILE", certifi.where())
os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())


def get_database_url() -> str:
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise ValueError(
            "DATABASE_URL is missing. "
            "Configure your Supabase PostgreSQL connection string."
        )

    if "sslmode=" not in database_url.lower():
        separator = "&" if "?" in database_url else "?"
        database_url = f"{database_url}{separator}sslmode=require"

    return database_url


def get_required_env(name: str) -> str:
    value = os.getenv(name)

    if not value:
        raise ValueError(f"{name} is missing from environment variables.")

    return value


# =====================================================
# LLM
# =====================================================

llm = ChatGroq(
    model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
    api_key=get_required_env("GROQ_API_KEY"),
    temperature=0,
    max_retries=2,
)


# =====================================================
# LANGGRAPH STATE
# =====================================================

class TravelState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    user_query: str
    flight_results: str
    hotel_results: str
    itinerary: str
    llm_calls: int


# =====================================================
# FLIGHT AGENT
# =====================================================

def flight_agent(state: TravelState):
    flight_data = search_flights(state["user_query"])

    return {
        "flight_results": str(flight_data),
        "messages": [
            AIMessage(content="Flight research completed.")
        ],
    }


# =====================================================
# HOTEL AGENT
# =====================================================

def hotel_agent(state: TravelState):
    query = f"Best hotels and accommodation options for {state['user_query']}"

    hotel_data = tavily_search(query)

    return {
        "hotel_results": str(hotel_data),
        "messages": [
            AIMessage(content="Hotel research completed.")
        ],
    }


# =====================================================
# ITINERARY AGENT
# =====================================================

def itinerary_agent(state: TravelState):
    prompt = f"""
Create a practical travel itinerary using the supplied research.

USER REQUEST:
{state["user_query"]}

FLIGHT RESEARCH:
{state["flight_results"]}

HOTEL RESEARCH:
{state["hotel_results"]}

Requirements:
- Organize the trip day by day.
- Consider the user's destination, dates and budget if provided.
- Do not invent flight availability, ticket prices or hotel availability.
- Clearly identify information that is unavailable or unverified.
- Do not assume dates or passenger details that the user did not provide.
- Make the itinerary realistic and easy to follow.
"""

    response = llm.invoke([
        SystemMessage(
            content="You are a careful and practical professional travel planner."
        ),
        HumanMessage(content=prompt),
    ])

    return {
        "itinerary": str(response.content),
        "messages": [response],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


# =====================================================
# FINAL RESPONSE AGENT
# =====================================================

def final_agent(state: TravelState):
    final_prompt = f"""
Prepare the final travel planning response.

USER REQUEST:
{state["user_query"]}

FLIGHT RESEARCH:
{state["flight_results"]}

HOTEL RESEARCH:
{state["hotel_results"]}

ITINERARY:
{state["itinerary"]}

Use these sections:

1. Trip Summary
2. Flight Information
3. Hotel Suggestions
4. Day-by-Day Itinerary
5. Estimated Budget
6. Final Recommendations

Important rules:
- Never invent flight schedules, ticket prices or hotel rates.
- Distinguish researched information from estimates.
- Mention when live flight pricing or hotel availability is unavailable.
- If budget information is missing, do not present a fabricated total.
- Explain important limitations clearly.
- Give practical recommendations based only on available information.
"""

    response = llm.invoke([
        SystemMessage(
            content="You are a professional AI travel planning assistant. "
                    "Be accurate, transparent and helpful."
        ),
        HumanMessage(content=final_prompt),
    ])

    return {
        "messages": [response],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


# =====================================================
# BUILD LANGGRAPH
# =====================================================

def build_graph():
    workflow = StateGraph(TravelState)

    workflow.add_node("flight_agent", flight_agent)
    workflow.add_node("hotel_agent", hotel_agent)
    workflow.add_node("itinerary_agent", itinerary_agent)
    workflow.add_node("final_agent", final_agent)

    workflow.add_edge(START, "flight_agent")
    workflow.add_edge("flight_agent", "hotel_agent")
    workflow.add_edge("hotel_agent", "itinerary_agent")
    workflow.add_edge("itinerary_agent", "final_agent")
    workflow.add_edge("final_agent", END)

    return workflow


# =====================================================
# DATABASE AND CHECKPOINTER
# =====================================================

_pool: ConnectionPool | None = None
_checkpointer: PostgresSaver | None = None
_travel_graph = None

_initialization_lock = threading.Lock()


def initialize_database():
    """
    Initialize the Supabase PostgreSQL connection pool
    and LangGraph PostgreSQL checkpointer.
    """

    global _pool, _checkpointer, _travel_graph

    if _travel_graph is not None:
        return _travel_graph

    with _initialization_lock:
        if _travel_graph is not None:
            return _travel_graph

        database_url = get_database_url()

        pool = ConnectionPool(
            conninfo=database_url,
            min_size=1,
            max_size=10,
            kwargs={
                "autocommit": True,
                "row_factory": dict_row,
                "connect_timeout": 15,
            },
            open=False,
        )

        try:
            pool.open(wait=True, timeout=30)

            checkpointer = PostgresSaver(pool)
            checkpointer.setup()

            workflow = build_graph()
            compiled_graph = workflow.compile(
                checkpointer=checkpointer
            )

            _pool = pool
            _checkpointer = checkpointer
            _travel_graph = compiled_graph

            return _travel_graph

        except Exception:
            pool.close()
            raise


def get_travel_graph():
    if _travel_graph is None:
        return initialize_database()

    return _travel_graph


def check_database_connection() -> bool:
    """
    Check whether Supabase PostgreSQL is reachable.
    """

    pool = _pool

    if pool is None:
        initialize_database()
        pool = _pool

    if pool is None:
        return False

    with pool.connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()

    return result is not None


def close_database_pool():
    """
    Close the PostgreSQL pool during application shutdown.
    """

    global _pool, _checkpointer, _travel_graph

    with _initialization_lock:
        if _pool is not None:
            _pool.close()

        _pool = None
        _checkpointer = None
        _travel_graph = None


# =====================================================
# RUN TRAVEL AGENT
# =====================================================

def run_travel_agent(
    user_input: str,
    thread_id: str | None = None,
):
    if not user_input or not user_input.strip():
        raise ValueError("Travel request cannot be empty.")

    if not thread_id:
        thread_id = f"user_{uuid.uuid4().hex}"

    travel_graph = get_travel_graph()

    config = {
        "configurable": {
            "thread_id": thread_id,
        },
        "recursion_limit": 20,
    }

    initial_state: TravelState = {
        "messages": [
            HumanMessage(content=user_input.strip())
        ],
        "user_query": user_input.strip(),
        "flight_results": "",
        "hotel_results": "",
        "itinerary": "",
        "llm_calls": 0,
    }

    result = travel_graph.invoke(
        initial_state,
        config=config,
    )

    final_message = result["messages"][-1]

    return {
        "thread_id": thread_id,
        "answer": final_message.content,
        "flight_results": result.get("flight_results", ""),
        "hotel_results": result.get("hotel_results", ""),
        "itinerary": result.get("itinerary", ""),
        "llm_calls": result.get("llm_calls", 0),
    }
