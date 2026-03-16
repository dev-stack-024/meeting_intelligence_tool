"""
Meeting router — exposes the /analyze endpoint.
Handles request validation, delegates to ai_service, and maps errors to HTTP responses.
"""

import httpx
from fastapi import APIRouter, HTTPException, status

from schemas.meeting import MeetingAnalysis, TranscriptRequest, ErrorResponse
from services.ai_service import analyze_transcript

router = APIRouter(prefix="/api/v1", tags=["Meeting Intelligence"])


@router.post(
    "/analyze",
    response_model=MeetingAnalysis,
    status_code=status.HTTP_200_OK,
    summary="Analyze a meeting transcript",
    description=(
        "Submit a raw meeting transcript and receive a structured analysis "
        "including summary, action items, risks, and decision points."
    ),
    responses={
        422: {"model": ErrorResponse, "description": "Validation error — transcript too short or blank."},
        502: {"model": ErrorResponse, "description": "Upstream LLM service error."},
        500: {"model": ErrorResponse, "description": "Internal server error."},
    },
)
async def analyze_meeting(request: TranscriptRequest) -> MeetingAnalysis:
    """
    Analyze a meeting transcript using an OSS LLM via OpenRouter.

    - Validates the transcript (min 50 chars, non-blank).
    - Calls OpenRouter with the configured model at temperature 0.2.
    - Returns structured JSON: summary, tasks, risks, decision_points.

    Args:
        request: TranscriptRequest containing the raw transcript.

    Returns:
        MeetingAnalysis: Structured meeting intelligence output.
    """
    try:
        return await analyze_transcript(request.transcript)

    except httpx.HTTPStatusError as exc:
        # OpenRouter returned a non-2xx status
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"LLM service error: {exc.response.status_code} — {exc.response.text[:200]}",
        ) from exc

    except httpx.RequestError as exc:
        # Network-level failure (timeout, DNS, etc.)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Could not reach LLM service: {exc}",
        ) from exc

    except ValueError as exc:
        # Malformed JSON or schema mismatch from LLM
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
