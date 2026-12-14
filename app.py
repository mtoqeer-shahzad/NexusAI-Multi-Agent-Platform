
import asyncio
import logging
import traceback
from typing import Any

import uvicorn

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend import run_travel_agent


# --------------------------------------------------
# Logging Configuration
# --------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


# --------------------------------------------------
# FastAPI Application
# --------------------------------------------------

app = FastAPI(
    title="NexusAI - Multi-Agent Travel Planner",
    description=(
        "Intelligent Agentic AI Travel Planning Platform "
        "powered by LangGraph, Groq, FastAPI and PostgreSQL."
    ),
    version="1.0.0",
)


# --------------------------------------------------
# CORS Configuration (React + TypeScript Frontend)
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4200",
        "http://127.0.0.1:4200",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# Request Schema
# --------------------------------------------------

class TravelRequest(BaseModel):

    message: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="User travel planning request"
    )

    thread_id: str | None = Field(
        default=None,
        description="Existing conversation thread ID"
    )


# --------------------------------------------------
# Response Schema
# --------------------------------------------------

class TravelResponse(BaseModel):

    success: bool

    thread_id: str

    answer: str

    flight_results: Any = None

    hotel_results: Any = None

    itinerary: Any = None

    llm_calls: int = 0


# --------------------------------------------------
# Health Response
# --------------------------------------------------

class HealthResponse(BaseModel):

    status: str

    message: str

    database: str


# --------------------------------------------------
# Root Endpoint
# --------------------------------------------------

@app.get(
    "/",
    tags=["System"]
)
async def root():

    return {
        "success": True,
        "app_name": "NexusAI",
        "message": "Welcome to NexusAI Multi-Agent Travel Planner",
        "version": "1.0.0",
        "documentation": "/docs",
        "health": "/health",
    }


# --------------------------------------------------
# Health Check
# --------------------------------------------------

@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["System"]
)
async def health_check():

    try:
        # The LangGraph PostgresSaver is initialized
        # in backend.py. Check its connection here.
        from backend import _conn

        with _conn.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()

        return {
            "status": "ok",
            "message": "NexusAI API is running",
            "database": "connected",
        }

    except Exception as e:

        logger.exception("Health check failed: %s", e)

        raise HTTPException(
            status_code=503,
            detail="Database connection is unavailable."
        )


# --------------------------------------------------
# Travel Planning Endpoint
# --------------------------------------------------

@app.post(
    "/api/travel",
    response_model=TravelResponse,
    tags=["Travel"]
)
async def travel_planner(
    request_data: TravelRequest
):

    user_message = request_data.message.strip()

    if not user_message:

        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty."
        )

    try:

        logger.info("Processing travel request")

        # Existing LangGraph workflow is synchronous.
        # Run it in a worker thread to avoid blocking
        # FastAPI's asynchronous event loop.
        result = await asyncio.to_thread(
            run_travel_agent,
            user_input=user_message,
            thread_id=request_data.thread_id
        )

        if not isinstance(result, dict):

            raise ValueError(
                "Invalid response from travel agent."
            )

        response_data = {
            "success": True,
            "thread_id": result["thread_id"],
            "answer": result["answer"],
            "flight_results": result.get("flight_results"),
            "hotel_results": result.get("hotel_results"),
            "itinerary": result.get("itinerary"),
            "llm_calls": result.get("llm_calls", 0),
        }

        logger.info(
            "Travel request completed | Thread: %s",
            response_data["thread_id"]
        )

        return response_data

    except HTTPException:
        raise

    except Exception as e:

        logger.error("Travel Agent Error: %s", e)
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing your travel request."
        )


# --------------------------------------------------
# Application Entry Point
# --------------------------------------------------

if __name__ == "__main__":

    uvicorn.run(
        "app:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )
