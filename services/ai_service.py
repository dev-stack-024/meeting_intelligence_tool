"""
AI Service — handles all communication with OpenRouter's API.
Uses an OSS model (default: LLaMA 3 8B Instruct) at temperature 0.2
for consistent, structured JSON output.
"""

import json
import httpx

from config import settings
from schemas.meeting import MeetingAnalysis


# System prompt that instructs the model to return strict JSON
SYSTEM_PROMPT = """You are a Meeting Intelligence assistant.
Analyze the provided meeting transcript and return ONLY a valid JSON object with this exact structure:
{
  "summary": "<2-4 sentence summary>",
  "tasks": [
    {"description": "...", "owner": "...", "due_date": "..."}
  ],
  "risks": [
    {"description": "...", "severity": "Low|Medium|High"}
  ],
  "decision_points": [
    {"decision": "...", "made_by": "..."}
  ]
}
Do NOT include markdown, code fences, or any text outside the JSON object.
If a field has no data, return an empty list [].
"""


async def analyze_transcript(transcript: str) -> MeetingAnalysis:
    """
    Send the transcript to OpenRouter and parse the structured response.

    Args:
        transcript: Raw meeting transcript text.

    Returns:
        MeetingAnalysis: Validated Pydantic model with summary, tasks, risks, decisions.

    Raises:
        ValueError: If the LLM returns malformed JSON or unexpected structure.
        httpx.HTTPStatusError: On non-2xx responses from OpenRouter.
        httpx.RequestError: On network-level failures.
    """

    headers = {
        "Authorization": f"Bearer {settings.openrouter_api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://meeting-intelligence-tool",  # OpenRouter attribution
        "X-Title": "Meeting Intelligence Tool",
    }

    payload = {
        "model": settings.model_name,
        "temperature": settings.temperature,
        "max_tokens": settings.max_tokens,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Meeting Transcript:\n\n{transcript}"},
        ],
    }

    # Debug — print key prefix and URL so we can confirm what's being sent
    print(f"[DEBUG] API key prefix: {settings.openrouter_api_key[:20]}...")
    print(f"[DEBUG] URL: {settings.openrouter_base_url}/chat/completions")
    print(f"[DEBUG] Model: {settings.model_name}")

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{settings.openrouter_base_url}/chat/completions",
            headers=headers,
            json=payload,
        )
        print(f"[DEBUG] Response status: {response.status_code}")
        print(f"[DEBUG] Response body: {response.text[:300]}")
        # Raise on 4xx / 5xx
        response.raise_for_status()

    data = response.json()

    # Extract the raw text content from the LLM response
    raw_content = _extract_content(data)

    # Parse and validate into our Pydantic model
    return _parse_analysis(raw_content)


def _extract_content(response_data: dict) -> str:
    """
    Pull the assistant message content from the OpenRouter response envelope.

    Args:
        response_data: Raw JSON dict from OpenRouter.

    Returns:
        The text content string from the first choice.

    Raises:
        ValueError: If the expected keys are missing.
    """
    try:
        return response_data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as exc:
        raise ValueError(f"Unexpected OpenRouter response structure: {exc}") from exc


def _parse_analysis(raw: str) -> MeetingAnalysis:
    """
    Parse the LLM's raw text output into a validated MeetingAnalysis model.

    Strips any accidental markdown fences before JSON parsing.

    Args:
        raw: Raw string returned by the LLM.

    Returns:
        MeetingAnalysis: Validated structured analysis.

    Raises:
        ValueError: If JSON is invalid or doesn't match the expected schema.
    """
    # Strip markdown code fences if the model added them despite instructions
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        # Remove first and last fence lines
        cleaned = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(f"LLM returned invalid JSON: {exc}\nRaw output: {raw[:300]}") from exc

    try:
        return MeetingAnalysis(**parsed)
    except Exception as exc:
        raise ValueError(f"LLM JSON does not match expected schema: {exc}") from exc
