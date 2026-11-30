
"""Groq LLM integration with validated JSON and recovery."""

import json
import re
import logging

from app.config import get_settings
from .errors import ProviderError
from .http import send

logger = logging.getLogger(__name__)

BASE = "https://api.groq.com/openai/v1"


def _headers(key: str) -> dict:
    return {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }


def _parse_json(content: str) -> dict:
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Empty model response")

    content = re.sub(
        r"<think>.*?</think>",
        "",
        content,
        flags=re.S,
    ).strip()

    content = re.sub(
        r"^```(?:json)?\s*",
        "",
        content,
        flags=re.I,
    )

    content = re.sub(
        r"\s*```$",
        "",
        content,
    ).strip()

    obj = json.loads(content)

    if not isinstance(obj, dict):
        raise ValueError("Expected a JSON object")

    return obj


async def chat_json(messages: list[dict]) -> dict:
    s = get_settings()

    if not s.groq_api_key or not s.groq_model:
        raise ProviderError(
            "groq",
            "not_configured",
            "GROQ_API_KEY and GROQ_MODEL must both be set",
        )

    base_body = {
        "model": s.groq_model,
        "messages": messages,
        "temperature": 0,
        "max_completion_tokens": 4096,
    }

    if s.groq_model == "qwen/qwen3.8-27b":
        base_body["reasoning_effort"] = "none"
        base_body["reasoning_format"] = "hidden"

    modes = ["json_object", "text"]

    for index, mode in enumerate(modes):

        body = {
            **base_body,
            "response_format": {
                "type": mode,
            },
        }

        if index > 0:
            body["messages"] = [
                *messages,
                {
                    "role": "user",
                    "content": (
                        "Return exactly one valid JSON object. "
                        "No Markdown, reasoning, explanations "
                        "or additional text. "
                        "Use double quotes for JSON keys and "
                        "string values. Omit irrelevant optional "
                        "fields. Do not invent missing information."
                    ),
                },
            ]

        try:
            r = await send(
                "groq",
                "POST",
                f"{BASE}/chat/completions",
                timeout=s.request_timeout,
                headers=_headers(s.groq_api_key),
                json=body,
            )

        except ProviderError as e:

            message = (e.message or "").lower()

            json_failure = (
                e.status == 400
                and (
                    "validate json" in message
                    or "failed_generation" in message
                    or "json validation" in message
                )
            )

            if json_failure and index == 0:
                logger.warning(
                    "Groq JSON mode failed; "
                    "retrying with locally validated text mode"
                )
                continue

            if json_failure:
                raise ProviderError(
                    "groq",
                    "invalid_output",
                    "Groq failed to generate valid JSON",
                    e.status,
                ) from e

            # Authentication, rate limits and unrelated
            # request errors must not be hidden.
            raise

        try:
            choice = r.json()["choices"][0]

            if choice.get("finish_reason") == "length":
                raise ValueError("Truncated response")

            content = choice["message"]["content"]

            result = _parse_json(content)

            logger.info(
                "Groq generated valid JSON using mode=%s",
                mode,
            )

            return result

        except (
            ValueError,
            KeyError,
            IndexError,
            TypeError,
        ) as e:

            logger.warning(
                "Groq response parsing failed: mode=%s error=%s",
                mode,
                type(e).__name__,
            )

            if index == 0:
                continue

            raise ProviderError(
                "groq",
                "invalid_output",
                "Model response was not a valid JSON object",
            ) from e

    raise ProviderError(
        "groq",
        "invalid_output",
        "All JSON generation attempts failed",
    )


async def verify() -> None:
    """Verify credentials and configured model availability."""

    s = get_settings()

    if not s.groq_api_key:
        raise ProviderError(
            "groq",
            "not_configured",
            "GROQ_API_KEY is not set",
        )

    if not s.groq_model:
        raise ProviderError(
            "groq",
            "not_configured",
            "GROQ_MODEL is not set",
        )

    r = await send(
        "groq",
        "GET",
        f"{BASE}/models",
        timeout=s.request_timeout,
        headers=_headers(s.groq_api_key),
    )

    ids = {
        m.get("id")
        for m in r.json().get("data", [])
    }

    if s.groq_model not in ids:
        raise ProviderError(
            "groq",
            "bad_request",
            f"Model '{s.groq_model}' is not available",
        )
