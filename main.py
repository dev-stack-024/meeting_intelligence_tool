"""
Meeting Intelligence Tool — FastAPI application entry point.
Mounts the meeting router and serves the static demo UI.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from routers.meeting import router as meeting_router

# ---------------------------------------------------------------------------
# App initialization
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Meeting Intelligence Tool",
    description=(
        "Analyzes meeting transcripts and extracts summaries, "
        "action items, risks, and decision points using an OSS LLM via OpenRouter."
    ),
    version="1.0.0",
)

# ---------------------------------------------------------------------------
# CORS — allow all origins for demo purposes
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(meeting_router)

# ---------------------------------------------------------------------------
# Serve the demo UI at root
# ---------------------------------------------------------------------------

@app.get("/", include_in_schema=False)
async def serve_ui() -> FileResponse:
    """Serve the demo index.html from the project root."""
    return FileResponse("index.html")


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.get("/health", tags=["Health"])
async def health() -> dict:
    """Simple liveness probe."""
    return {"status": "ok"}
