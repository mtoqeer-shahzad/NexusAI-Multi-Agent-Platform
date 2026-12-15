# NexusAI – Multi-Agent Travel Planner

<p align="center">
  <strong>An AI-powered travel planning platform built with LangGraph, FastAPI, Angular, Groq, AviationStack, Tavily, and Supabase PostgreSQL.</strong>
</p>

<p align="center">
  <a href="https://nexus-ai-multi-agent-platform-plum.vercel.app/">Live Demo</a> ·
  <a href="https://nexusai-multi-agent-platform-xp4z.onrender.com/docs">API Documentation</a> ·
  <a href="https://nexusai-multi-agent-platform-xp4z.onrender.com/health">Backend Health</a> ·
  <a href="https://github.com/mtoqeer-shahzad/NexusAI-Multi-Agent-Platform">GitHub Repository</a>
</p>

---

## Overview

**NexusAI** is a multi-agent AI travel planner. A user submits a natural-language travel request, and the backend coordinates a LangGraph workflow to gather travel information and prepare a structured trip plan.

The application combines a modern Angular frontend with a FastAPI backend. LangGraph orchestrates the workflow, Groq provides LLM inference, AviationStack is used for flight-related data, Tavily is used for web search, and Supabase PostgreSQL provides persistent database/checkpoint storage.

The application is deployed online and can be opened from desktop and mobile browsers.

## Live Application

| Component | URL |
|---|---|
| Frontend | https://nexus-ai-multi-agent-platform-plum.vercel.app/ |
| Backend API | https://nexusai-multi-agent-platform-xp4z.onrender.com |
| Swagger / OpenAPI docs | https://nexusai-multi-agent-platform-xp4z.onrender.com/docs |
| Health endpoint | https://nexusai-multi-agent-platform-xp4z.onrender.com/health |
| GitHub repository | https://github.com/mtoqeer-shahzad/NexusAI-Multi-Agent-Platform |

> **Note:** The backend is hosted on a free Render instance. After inactivity, its first request may take longer because the service can spin down and start again.

## Key Features

- Natural-language travel requests.
- Multi-agent workflow orchestration with LangGraph.
- Flight-related data retrieval through AviationStack.
- Hotel and destination web research through Tavily.
- LLM-powered itinerary generation using Groq.
- Persistent conversation/thread support through a `thread_id`.
- Supabase PostgreSQL integration for LangGraph persistence/checkpointing.
- FastAPI REST API with request validation and interactive Swagger documentation.
- Angular frontend deployed on Vercel.
- CORS configuration for local development and the deployed frontend.
- Health endpoint to check backend and database connectivity.
- Responsive web access from desktop and mobile browsers.

## Technology Stack

### Frontend
- Angular
- TypeScript
- SCSS
- RxJS
- Angular HttpClient

### Backend and AI
- Python 3.11
- FastAPI
- Pydantic
- LangChain
- LangGraph
- Groq
- AviationStack API
- Tavily Search API

### Database and Persistence
- Supabase PostgreSQL
- `langgraph-checkpoint-postgres`
- PostgreSQL connection pool

### Development and Deployment
- `uv` for Python dependency and environment management
- Docker
- Git and GitHub
- Vercel (frontend)
- Render (backend)

## Multi-Agent Workflow

The backend workflow is coordinated by LangGraph. The high-level flow is:

```mermaid
flowchart TD
    A[User submits travel request] --> B[Angular frontend]
    B --> C[FastAPI POST /api/travel]
    C --> D[Load or create conversation thread]
    D --> E[LangGraph workflow]
    E --> F[Flight Agent]
    F --> G[Flight data via AviationStack]
    G --> H[Hotel Research Agent]
    H --> I[Hotel and destination research via Tavily]
    I --> J[Itinerary Agent]
    J --> K[Generate trip itinerary with Groq]
    K --> L[Final Response Agent]
    L --> M[Format final travel plan]
    M --> N[Persist workflow state/checkpoint in PostgreSQL]
    N --> O[FastAPI JSON response]
    O --> P[Angular displays travel plan]
```

### Workflow stages

1. **User request:** The user enters a trip request in the Angular application, for example, a multi-day trip from Lahore to Dubai.
2. **API request:** Angular sends the request to the FastAPI `/api/travel` endpoint.
3. **Thread handling:** The backend uses the supplied `thread_id` when continuing a conversation, or creates a new thread when one is not supplied.
4. **Flight Agent:** The workflow retrieves flight-related information using AviationStack.
5. **Hotel Research Agent:** The workflow researches hotel and destination information using Tavily.
6. **Itinerary Agent:** Groq is used to generate an itinerary based on the available information.
7. **Final Response Agent:** The workflow prepares the final response and supporting result fields.
8. **Persistence:** LangGraph checkpoint/state persistence uses the configured PostgreSQL database.
9. **Response:** FastAPI returns the travel plan and related result fields to the Angular frontend.

> This is a high-level representation of the workflow. Exact node names, transitions, tool behavior, and state fields are defined in the backend source code.

## Architecture

```mermaid
flowchart LR
    U[User / Mobile Browser] --> FE[Angular Frontend]
    FE -->|HTTPS JSON request| API[FastAPI Backend]
    API --> LG[LangGraph Orchestrator]
    LG --> GR[Groq LLM]
    LG --> AV[AviationStack]
    LG --> TV[Tavily Search]
    LG <--> DB[(Supabase PostgreSQL)]
    API -->|JSON response| FE
```

## Example Request

**User prompt:**

```text
Plan a 2-day trip to Dubai from Lahore.
```

**API endpoint:**

```http
POST https://nexusai-multi-agent-platform-xp4z.onrender.com/api/travel
Content-Type: application/json
```

**Request body:**

```json
{
  "message": "Plan a 2-day trip to Dubai from Lahore.",
  "thread_id": null
}
```

**Response structure:**

```json
{
  "success": true,
  "thread_id": "generated-or-existing-thread-id",
  "answer": "Your generated travel plan...",
  "flight_results": "Flight-related search results...",
  "hotel_results": "Hotel research results...",
  "itinerary": "Suggested itinerary...",
  "llm_calls": 0
}
```

The values above illustrate the response shape. Actual content, thread ID, and LLM call count depend on the request and workflow execution.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Basic API information |
| `GET` | `/health` | Backend and database health check |
| `POST` | `/api/travel` | Generate a travel plan |
| `GET` | `/docs` | Interactive Swagger API documentation |

### Health check

Open:

https://nexusai-multi-agent-platform-xp4z.onrender.com/health

A healthy response currently has this structure:

```json
{
  "status": "healthy",
  "database": "connected",
  "message": "NexusAI and Supabase are running successfully."
}
```

## Project Structure

The repository is organized around a Python backend and a nested Angular frontend. The main paths are:

```text
NexusAI-Multi-Agent-Platform/
│
├── app.py                         # FastAPI application and REST endpoints
├── backend.py                     # LangGraph workflow and database integration
├── flight_tool.py                 # Flight-data integration
├── Dockerfile                     # Backend container configuration
├── .dockerignore                  # Docker build exclusions
├── pyproject.toml                 # Python project and dependencies
├── uv.lock                        # Locked Python dependencies
│
├── frontend/
│   └── frontend/
│       ├── src/
│       │   └── app/
│       │       ├── services/
│       │       │   └── travel.ts  # Frontend API service
│       │       └── ...
│       ├── angular.json
│       ├── package.json
│       └── ...
│
└── README.md
```

> This is a concise overview, not a complete listing of every source file. Add any additional modules that exist in your current repository.

## Run Locally

### Prerequisites

Install the following:

- Python 3.11
- `uv`
- Node.js and npm
- Angular CLI (optional if using `npx ng`)
- Git

### 1. Clone the repository

```bash
git clone https://github.com/mtoqeer-shahzad/NexusAI-Multi-Agent-Platform.git
cd NexusAI-Multi-Agent-Platform
```

### 2. Configure backend environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
TAVILY_API_KEY=your_tavily_api_key
AVIATION_API_KEY=your_aviationstack_api_key
DATABASE_URL=your_supabase_postgresql_connection_string
```

Use your own credentials from the relevant providers. **Never commit `.env` files, API keys, database passwords, or other secrets to GitHub.**

### 3. Install backend dependencies

```bash
uv sync
```

### 4. Start the backend

From the repository root:

```bash
uv run uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

Backend URLs:

- API root: http://127.0.0.1:8000/
- Health: http://127.0.0.1:8000/health
- Swagger docs: http://127.0.0.1:8000/docs

### 5. Configure and start the frontend

Open a second terminal:

```bash
cd frontend/frontend
npm install
```

Start Angular:

```bash
npx ng serve
```

Open:

http://localhost:4200/

### 6. Frontend API URL

The Angular travel service should point to the local backend during local development:

```typescript
private readonly apiUrl = 'http://127.0.0.1:8000/api/travel';
```

For production, it should point to the deployed Render endpoint:

```typescript
private readonly apiUrl =
  'https://nexusai-multi-agent-platform-xp4z.onrender.com/api/travel';
```

If you switch between local and production environments, use Angular environment configuration rather than repeatedly editing the service URL.

## Environment Variables

| Variable | Purpose |
|---|---|
| `GROQ_API_KEY` | Authenticates requests to Groq |
| `GROQ_MODEL` | Selects the Groq model |
| `TAVILY_API_KEY` | Authenticates Tavily search requests |
| `AVIATION_API_KEY` | Authenticates AviationStack requests |
| `DATABASE_URL` | Supabase PostgreSQL connection string |

Set these variables in your local `.env` file and in the backend hosting provider's environment settings. Do not expose their values in source code, screenshots, logs, or commits.

## Deployment

### Frontend – Vercel

The Angular frontend is deployed on Vercel.

Production URL:

https://nexus-ai-multi-agent-platform-plum.vercel.app/

Current project configuration:

- Root directory: `frontend/frontend`
- Build command: `npm run build`
- Output directory: `dist/frontend/browser`
- Install command: `npm install`

### Backend – Render

The FastAPI backend is deployed on Render using Docker.

Production base URL:

https://nexusai-multi-agent-platform-xp4z.onrender.com

The Docker container starts the FastAPI application using the Render-provided `PORT` environment variable. Backend secrets are configured through Render environment variables.

### Database – Supabase

Supabase PostgreSQL is used for persistent workflow/checkpoint storage. The backend initializes the database connection during application startup and closes the connection pool during shutdown.

## Security Notes

- Keep `.env` out of Git.
- Never commit API keys or database credentials.
- Configure CORS with only the frontend origins that should access the API.
- Use HTTPS for deployed frontend and backend communication.
- Rotate any credential that has accidentally been exposed.
- Avoid returning internal exception details or secrets to public API responses.
- Apply appropriate rate limits and authentication before exposing the service to broader public use.

## Current Deployment Notes

- Frontend is deployed on Vercel.
- Backend is deployed on Render.
- Supabase PostgreSQL connectivity has been verified through the backend health endpoint.
- The deployed website can be opened from mobile browsers.
- Render's free instance may spin down after inactivity, so the first request can have a cold-start delay.
- Third-party API availability, quotas, and response quality can affect travel-plan generation.

## Future Improvements

Potential next steps for the project:

- Add authentication and user profiles.
- Add environment-based API configuration for local and production builds.
- Add automated backend and frontend tests to CI.
- Add structured logging, request IDs, and error monitoring.
- Add retries, timeouts, and graceful handling for third-party API failures.
- Add caching for repeated searches where appropriate.
- Improve itinerary validation and source attribution.
- Add live flight-status and booking-provider integrations where supported.
- Add stronger mobile UI testing and accessibility checks.
- Add rate limiting and API abuse protection.
- Add deployment health checks and automated release workflows.

## Contributing

Contributions, suggestions, and issue reports are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Make and test your changes.
4. Commit your changes with a clear message.
5. Open a pull request describing the changes.

## Author

**Muhammad Toqeer**

GitHub: https://github.com/mtoqeer-shahzad

## License

No license has been specified yet. If you intend this repository to be reused, modified, or distributed by others, add an appropriate `LICENSE` file and update this section.

---

<p align="center">
  Built with Python, LangGraph, FastAPI, Angular, Groq, and Supabase.
</p>
