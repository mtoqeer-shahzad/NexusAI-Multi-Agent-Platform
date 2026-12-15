
import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend import (
    run_travel_agent,
    initialize_database,
    close_database_pool,
    check_database_connection,
)


# =====================================================
# LOGGING
# =====================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger("NexusAI")


# =====================================================
# APPLICATION LIFESPAN
# =====================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting NexusAI application...")

    try:
        await asyncio.to_thread(initialize_database)

        logger.info("Supabase PostgreSQL connected successfully.")
        logger.info("LangGraph workflow initialized successfully.")

    except Exception:
        logger.exception("Application startup failed.")
        raise

    yield

    logger.info("Shutting down NexusAI application...")

    try:
        await asyncio.to_thread(close_database_pool)
        logger.info("Database connection pool closed.")

    except Exception:
        logger.exception("Database shutdown error.")


# =====================================================
# FASTAPI APPLICATION
# =====================================================

app = FastAPI(
    title="NexusAI - Multi-Agent Travel Planner",
    description=(
        "An AI-powered multi-agent travel planning platform "
        "built with FastAPI, LangGraph, Groq and Supabase."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


# =====================================================
# CORS CONFIGURATION
# =====================================================

allowed_origins = [
    "http://localhost:4200",
    "http://127.0.0.1:4200",
    "http://localhost:5173",
    "http://localhost:3000",
    "https://nexus-ai-multi-agent-platform-ten.vercel.app",
    "https://nexus-ai-multi-agent-platform-plum.vercel.app",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================================
# REQUEST MODEL
# =====================================================

class TravelRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="User's travel planning request.",
    )

    thread_id: Optional[str] = Field(
        default=None,
        description="Existing LangGraph conversation thread ID.",
    )


# =====================================================
# RESPONSE MODEL
# =====================================================

class TravelResponse(BaseModel):
    success: bool
    thread_id: str
    answer: str
    flight_results: str
    hotel_results: str
    itinerary: str
    llm_calls: int


# =====================================================
# HEALTH RESPONSE MODEL
# =====================================================

class HealthResponse(BaseModel):
    status: str
    database: str
    message: str


# =====================================================
# ROOT ENDPOINT
# =====================================================

@app.get("/")
async def root():
    return {
        "success": True,
        "name": "NexusAI",
        "description": "Multi-Agent Travel Planner",
        "version": "1.0.0",
        "message": "NexusAI Multi-Agent Platform is running.",
        "docs": "/docs",
        "health": "/health",
    }


# =====================================================
# HEALTH CHECK ENDPOINT
# =====================================================

@app.get(
    "/health",
    response_model=HealthResponse,
)
async def health_check():
    try:
        database_connected = await asyncio.to_thread(
            check_database_connection
        )

        if database_connected:
            return HealthResponse(
                status="healthy",
                database="connected",
                message="NexusAI and Supabase are running successfully.",
            )

        raise HTTPException(
            status_code=503,
            detail={
                "status": "unhealthy",
                "database": "disconnected",
                "message": "Database connection is unavailable.",
            },
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("Health check failed.")

        raise HTTPException(
            status_code=503,
            detail={
                "status": "unhealthy",
                "database": "disconnected",
                "message": "Database health check failed.",
            },
        )


# =====================================================
# TRAVEL PLANNER ENDPOINT
# =====================================================

@app.post(
    "/api/travel",
    response_model=TravelResponse,
)
async def travel_planner(request: TravelRequest):

    user_input = request.message.strip()

    if not user_input:
        raise HTTPException(
            status_code=400,
            detail="Travel request cannot be empty.",
        )

    try:
        logger.info("Processing travel request.")

        result = await asyncio.to_thread(
            run_travel_agent,
            user_input=user_input,
            thread_id=request.thread_id,
        )

        logger.info(
            "Travel request completed. Thread ID: %s",
            result["thread_id"],
        )

        return TravelResponse(
            success=True,
            thread_id=result["thread_id"],
            answer=result["answer"],
            flight_results=result.get("flight_results", ""),
            hotel_results=result.get("hotel_results", ""),
            itinerary=result.get("itinerary", ""),
            llm_calls=result.get("llm_calls", 0),
        )

    except ValueError as error:
        logger.warning("Invalid travel request: %s", error)

        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception:
        logger.exception("Travel planning failed.")

        raise HTTPException(
            status_code=500,
            detail=(
                "Travel planning failed. "
                "Please try again or check the backend logs."
            ),
        )


# =====================================================
# APPLICATION ENTRY POINT
# =====================================================

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
    )
