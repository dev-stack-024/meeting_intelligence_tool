"""
Pydantic schemas (request/response models) for the Meeting Intelligence API.
All models include field-level validation and descriptions.
"""

from pydantic import BaseModel, Field, field_validator
from typing import List


# ---------------------------------------------------------------------------
# Request Models
# ---------------------------------------------------------------------------

class TranscriptRequest(BaseModel):
    """Payload sent by the client containing the raw meeting transcript."""

    transcript: str = Field(
        ...,
        min_length=50,
        max_length=50_000,
        description="Raw meeting transcript text. Must be at least 50 characters.",
        examples=["Alice: Let's ship the feature by Friday. Bob: Agreed, but we need QA sign-off first."],
    )

    @field_validator("transcript")
    @classmethod
    def transcript_must_not_be_blank(cls, v: str) -> str:
        """Reject transcripts that are only whitespace."""
        if not v.strip():
            raise ValueError("Transcript must not be blank or whitespace only.")
        return v.strip()


# ---------------------------------------------------------------------------
# Response Sub-Models
# ---------------------------------------------------------------------------

class Task(BaseModel):
    """A single actionable task extracted from the transcript."""

    description: str = Field(..., description="What needs to be done.")
    owner: str = Field(default="Unassigned", description="Person responsible for the task.")
    due_date: str = Field(default="Not specified", description="Deadline if mentioned.")


class Risk(BaseModel):
    """A risk or concern identified in the meeting."""

    description: str = Field(..., description="Description of the risk.")
    severity: str = Field(
        default="Medium",
        description="Severity level: Low | Medium | High.",
        pattern="^(Low|Medium|High)$",
    )


class DecisionPoint(BaseModel):
    """A key decision made during the meeting."""

    decision: str = Field(..., description="The decision that was made.")
    made_by: str = Field(default="Team", description="Who made the decision.")


# ---------------------------------------------------------------------------
# Top-Level Response Model
# ---------------------------------------------------------------------------

class MeetingAnalysis(BaseModel):
    """Full structured analysis returned by the Meeting Intelligence API."""

    summary: str = Field(..., description="Concise summary of the meeting (2-4 sentences).")
    tasks: List[Task] = Field(default_factory=list, description="List of action items.")
    risks: List[Risk] = Field(default_factory=list, description="List of identified risks.")
    decision_points: List[DecisionPoint] = Field(
        default_factory=list, description="Key decisions made during the meeting."
    )


# ---------------------------------------------------------------------------
# Error Response Model
# ---------------------------------------------------------------------------

class ErrorResponse(BaseModel):
    """Standard error envelope returned on failures."""

    detail: str = Field(..., description="Human-readable error message.")
    code: str = Field(..., description="Machine-readable error code.")
