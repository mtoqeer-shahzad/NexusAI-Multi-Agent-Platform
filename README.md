# NexusAI — Multi-Agent Travel Planner

> **Intelligent travel planning, powered by AI.**

NexusAI is an AI-powered travel-planning application. A user submits a natural-language trip request through an Angular web interface. The FastAPI backend runs a LangGraph workflow, gathers research outputs, and returns a consolidated travel plan.

## 1. Project Overview

The application is designed to help users:
- Describe a trip using natural language.
- Research flight information.
- Explore accommodation-related information.
- Generate a day-by-day itinerary.
- View a consolidated AI-generated travel response.
- Copy the result or export it as a PDF.
- Associate workflow state with a thread ID.

**Important data limitation:** The current AviationStack integration provides flight-status/live-flight information, not bookable future fares. General web-search results are research leads, not verified hotel availability or confirmed reservations. The application must not present generated fares, connections, availability, discounts, or bookings as confirmed unless a suitable provider verifies them.

## 2. Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | Angular 22 | Web application UI |
| Frontend language | TypeScript | UI logic and typed API models |
| Styling | SCSS | Responsive design and theme |
| Markdown | `ngx-markdown` | Render AI and research content |
| HTTP | Angular `HttpClient` | Call backend endpoints |
| PDF export | `html2pdf.js` | Browser-side report export |
| Backend | FastAPI | REST API |
| Backend language | Python 3.11 | API and workflow implementation |
| Agent orchestration | LangGraph | Multi-agent workflow and shared state |
| LLM framework | LangChain | LLM and tool integration |
| LLM provider | Groq | Model inference |
| Configured model | `llama-3.3-70b-versatile` | Agent and response generation |
| Flight data | AviationStack | Live/status flight data |
| Web research | Tavily Search | External web research |
| Checkpointing | LangGraph `PostgresSaver` | Persist workflow checkpoints |
| Database | PostgreSQL on Supabase | Checkpoint storage |
| Python tooling | `uv` | Python environment and dependencies |
| Frontend tooling | npm / Angular CLI | Packages and Angular development server |

Exact installed versions should be checked in the project's dependency files.

## 3. High-Level Architecture

```mermaid
flowchart TD
    U[User] --> UI[Angular 22 Frontend]
    UI -->|POST /api/travel| API[FastAPI Backend]
    API --> RUN[run_travel_agent]
    RUN --> GRAPH[LangGraph Workflow]
    GRAPH --> FA[Flight Agent]
    FA --> FT[AviationStack Tool]
    FT --> HA[Hotel Research Agent]
    HA --> WEB[Tavily Search]
    WEB --> IA[Itinerary Agent]
    IA --> LLM[Groq LLM]
    LLM --> FINAL[Final Response Agent]
    GRAPH <--> DB[(PostgreSQL / Supabase)]
    FINAL --> RESP[API JSON Response]
    RESP --> UI
    UI --> VIEW[Travel Plan Dashboard]
    VIEW --> PDF[PDF Export]
```

## 4. End-to-End Workflow

### Step 1 — User submits a travel request

The user enters a trip request in the Angular interface. A useful request may include:
- Departure city or airport.
- Destination.
- Travel dates and duration.
- Number of travellers.
- Budget and currency.
- Accommodation preferences.
- Interests and sightseeing preferences.

### Step 2 — Angular sends the request

The Angular `Travel` service uses `HttpClient` to call:

```http
POST http://127.0.0.1:8000/api/travel
Content-Type: application/json
```

Example request:

```json
{
  "message": "Plan a 7-day trip from Lahore to Japan for 2 adults, including flights, hotels, sightseeing and budget."
}
```

An optional `thread_id` can be supplied to continue an existing workflow thread.

### Step 3 — FastAPI receives the request

The FastAPI endpoint:
1. Validates the incoming request model.
2. Reads the message and optional thread ID.
3. Calls `run_travel_agent(...)`.
4. Runs the synchronous workflow invocation using `asyncio.to_thread`.
5. Returns the workflow output as JSON.

### Step 4 — LangGraph starts the workflow

The shared `TravelState` carries data between nodes.

| State field | Purpose |
|---|---|
| `messages` | Workflow and LLM messages |
| `user_query` | Original user request |
| `flight_results` | Flight research output |
| `hotel_results` | Accommodation research output |
| `itinerary` | Itinerary output |
| `llm_calls` | Tracked LLM-call count |

The graph runs in this order:

```text
START
  |
  v
Flight Agent
  |
  v
Hotel Agent
  |
  v
Itinerary Agent
  |
  v
Final Response Agent
  |
  v
END
```

### Step 5 — Flight Agent

The Flight Agent receives the user's query and calls the flight-search tool.

**Technologies:** Python, LangGraph, AviationStack API, and `requests`.

Current responsibilities:
- Extract route information where possible.
- Request flight-status/live-flight data.
- Format the returned records for the workflow.

**Limitation:** AviationStack flight-status data is not a flight-ticket pricing or booking service. It does not establish future availability or ticket prices for a requested date. If origin or destination cannot be identified, the application should not silently return unrelated global flight records.

### Step 6 — Hotel Research Agent

The Hotel Research Agent gathers accommodation-related web research.

**Technologies:** LangGraph, LangChain tools, Tavily Search, and Groq.

Current responsibilities:
- Use the trip request as search context.
- Collect relevant web research.
- Pass findings to later workflow nodes.

**Limitation:** General web results may be travel articles or destination guides rather than hotels with verified room availability and prices. Treat them as research leads, not confirmed inventory.

### Step 7 — Itinerary Agent

The Itinerary Agent uses the request and available research to prepare a day-by-day plan.

**Technologies:** LangGraph, LangChain, and Groq.

Current responsibilities:
- Interpret destination, duration, and preferences.
- Organize activities into a day-by-day itinerary.
- Use available flight and accommodation research as context.

**Grounding requirement:** The agent must distinguish verified facts from suggestions. It must not invent flight connections, fares, hotel availability, discounts, or booking confirmations.

### Step 8 — Final Response Agent

The Final Response Agent consolidates:
- Original user request.
- Flight research.
- Hotel research.
- Itinerary output.

It produces the final user-facing answer.

### Step 9 — PostgreSQL checkpointing

The project uses LangGraph `PostgresSaver` with PostgreSQL hosted by Supabase. The backend initializes the checkpointer and compiles the graph with it. The thread ID identifies the workflow checkpoint thread.

This persists LangGraph checkpoint state. It is not a booking database and does not prove that reservations have been made.

### Step 10 — FastAPI returns the response

The API response includes:

| Field | Meaning |
|---|---|
| `success` | Whether the API operation succeeded |
| `thread_id` | Workflow thread identifier |
| `answer` | Final AI-generated travel response |
| `flight_results` | Flight research output |
| `hotel_results` | Accommodation research output |
| `itinerary` | Itinerary output |
| `llm_calls` | Tracked LLM-call count |

### Step 11 — Angular displays the plan

The Angular component receives the response and updates its UI state. The dashboard displays:
- Final travel recommendations.
- Workflow status.
- LLM-call count.
- Thread ID.
- Flight research.
- Hotel research.
- Detailed itinerary.

`ngx-markdown` renders Markdown returned by the backend.

The current loading indicator represents a pending API request. It is not a live progress percentage or proof of individual agent completion unless the backend exposes real progress events.

### Step 12 — Copy and PDF export

The user can copy the generated result or export the report using `html2pdf.js`.

The PDF is generated in the browser from the report content. The browser-only PDF library is dynamically imported inside the download method to avoid evaluating it during Angular server-side rendering.

## 5. Project Structure

This is a logical overview based on the discussed implementation. It is not a verified listing of every file in the working directory.

```text
NexusAI-Multi-Agent-Platform/
│
├── app.py
│   └── FastAPI app, request/response models, CORS, endpoints
│
├── backend.py
│   └── LangGraph state, agent nodes, graph, checkpointer,
│       and workflow invocation
│
├── tools/
│   ├── flight_tool.py
│   │   └── AviationStack integration and flight formatting
│   └── ...
│       └── Other research tools
│
├── .env
│   └── API keys and database configuration
│
├── pyproject.toml
│   └── Python project and dependencies
│
└── frontend/
    └── frontend/
        ├── public/
        │   ├── logo.png
        │   └── favicon.png
        ├── src/
        │   ├── index.html
        │   └── app/
        │       ├── app.ts
        │       ├── app.html
        │       ├── app.scss
        │       ├── app.config.ts
        │       ├── app.routes.ts
        │       └── services/
        │           └── travel.ts
        ├── angular.json
        └── package.json
```

## 6. API Overview

### Travel planning

```http
POST /api/travel
```

Example request:

```json
{
  "message": "Plan a 5-day trip to Dubai for two adults.",
  "thread_id": null
}
```

Example response shape (illustrative, not live API output):

```json
{
  "success": true,
  "thread_id": "example-thread-id",
  "answer": "Your AI-generated travel plan...",
  "flight_results": "Flight research output...",
  "hotel_results": "Hotel research output...",
  "itinerary": "Day-by-day itinerary...",
  "llm_calls": 4
}
```

### Health check

```http
GET /health
```

Use this endpoint to check whether the backend service responds.

## 7. Environment Configuration

Keep credentials in a local `.env` file. Never commit secrets to GitHub.

Example keys (verify exact variable names against the current backend code):

```env
GROQ_API_KEY=your_groq_api_key
AVIATIONSTACK_API_KEY=your_aviationstack_api_key
TAVILY_API_KEY=your_tavily_api_key
DATABASE_URL=your_supabase_postgresql_connection_string
```

### Security checklist

- Add `.env` to `.gitignore`.
- Store credentials in environment variables.
- Rotate credentials that have been exposed.
- Restrict database access and use secure connection settings.
- Validate API requests.
- Do not return secrets or sensitive provider errors to the frontend.
- Configure CORS for the required frontend origins only.

## 8. Run Locally

### Backend

Open PowerShell in the project root:

```powershell
cd D:\NewProject\NexusAI-Multi-Agent-Platform
uv run uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

Backend address:

```text
http://127.0.0.1:8000
```

### Frontend

Open a second PowerShell terminal:

```powershell
cd D:\NewProject\NexusAI-Multi-Agent-Platform\frontend\frontend
npm install
ng serve
```

Frontend address:

```text
http://localhost:4200
```

Keep both development servers running while testing the application.

## 9. Current Status and Known Limitations

The discussed implementation has successfully connected the Angular frontend to FastAPI and executed the LangGraph workflow. The frontend has displayed the final answer and individual research sections.

Areas that need further production-grade work:

1. **Flight search:** Add a suitable flight-offer/pricing API for future travel searches.
2. **Route extraction:** Require valid origin and destination; do not return unrelated global flights if parsing fails.
3. **Date handling:** Validate requested dates and confirm provider data covers them.
4. **Hotel search:** Add a provider that returns structured listings, prices, and verified availability if required.
5. **Itinerary grounding:** Prevent unsupported flight connections, prices, promotions, and booking claims.
6. **Budget validation:** Calculate subtotals and totals consistently with explicit currencies and assumptions.
7. **Error handling:** Handle provider failures, empty results, timeouts, and rate limits.
8. **Progress updates:** Add a streaming/event endpoint for genuine per-agent progress.
9. **Testing:** Add unit, integration, and end-to-end tests for tools, graph nodes, API contracts, and frontend behavior.
10. **Deployment:** Configure hosting, HTTPS, secrets, logging, monitoring, and database connection management.

## 10. Suggested Development Roadmap

1. Improve origin, destination, and date extraction.
2. Integrate a flight-offer API for future dates and fare comparisons.
3. Add structured hotel search with verified availability and prices.
4. Define typed Pydantic schemas for agent outputs.
5. Add source references and validation to research results.
6. Add budget calculations and consistency checks.
7. Add LangSmith tracing and evaluation.
8. Add real workflow progress streaming to Angular.
9. Add automated backend and frontend tests.
10. Deploy the frontend and backend with secure production configuration.

## 11. Project Summary

NexusAI demonstrates an end-to-end Agentic AI application architecture:

- **Frontend:** Angular 22, TypeScript, SCSS.
- **API:** FastAPI and Pydantic.
- **Orchestration:** LangGraph.
- **LLM integration:** LangChain and Groq.
- **External research:** AviationStack and Tavily.
- **Persistence:** PostgreSQL, Supabase, and LangGraph `PostgresSaver`.
- **Frontend output:** Markdown rendering and browser-side PDF export.
- **Development tooling:** Python 3.11, `uv`, npm, and Angular CLI.

### Workflow at a glance

```text
User Request
    ↓
Angular Frontend
    ↓
FastAPI Endpoint
    ↓
LangGraph StateGraph
    ↓
Flight Agent
    ↓
Hotel Research Agent
    ↓
Itinerary Agent
    ↓
Final Response Agent
    ↓
Structured API Response
    ↓
Angular Travel Dashboard
    ↓
Copy / PDF Export
```

**NexusAI — Plan. Explore. Travel Smarter.**
