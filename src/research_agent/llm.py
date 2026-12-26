"""Gemini structured-output wrapper with rate-limit/transient retry."""

from __future__ import annotations

import os
import time
from typing import Type, TypeVar

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

DEFAULT_MODEL = "gemini-3.5-flash-lite"


def _is_retryable(exc: Exception) -> bool:
    msg = str(exc).lower()
    return any(
        tok in msg
        for tok in ("429", "503", "rate limit", "resource_exhausted", "quota", "unavailable", "timeout")
    )


def call_gemini_structured(
    prompt: str,
    schema: Type[T],
    system_instruction: str = "",
    model_name: str | None = None,
    retry_delays: tuple[float, ...] = (4.0, 8.0),
) -> T:
    """Send one prompt to Gemini and validate a Pydantic response, retrying on transient/rate-limit errors."""
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY environment variable.")

    model = model_name or os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
    client = genai.Client(api_key=api_key)
    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=schema,
        temperature=0.1,
        system_instruction=system_instruction or None,
    )

    last_exc: Exception | None = None
    for attempt in range(len(retry_delays) + 1):
        try:
            resp = client.models.generate_content(model=model, contents=prompt, config=config)
            raw_text = (resp.text or "").strip()
            return schema.model_validate_json(raw_text)
        except Exception as exc:
            last_exc = exc
            if _is_retryable(exc) and attempt < len(retry_delays):
                time.sleep(retry_delays[attempt])
                continue
            raise
    assert last_exc is not None
    raise last_exc
