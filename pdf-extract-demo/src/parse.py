"""LLM-powered parsing: raw invoice text -> structured Invoice.

Uses OpenAI structured outputs (`client.beta.chat.completions.parse`)
so the model response is constrained to the Invoice JSON schema. The
API key is read from the OPENAI_API_KEY environment variable.
"""

from __future__ import annotations

import os

from dotenv import load_dotenv
from openai import OpenAI

from src.schemas import Invoice

# Pick up OPENAI_API_KEY from a local .env if present (real env vars win).
load_dotenv()

# Cheap and strong at extraction; swap here to upgrade the whole pipeline.
DEFAULT_MODEL = "gpt-4o-mini"

_SYSTEM_PROMPT = (
    "You are a precise invoice-data extraction engine. "
    "Extract the fields exactly as printed on the invoice text you are given. "
    "Normalize the date to ISO YYYY-MM-DD and the currency to its ISO 4217 code. "
    "Do not invent values: if tax is not shown, use 0. "
    "Line item amounts, subtotal, tax and total must be the numbers printed on "
    "the document, not recomputed."
)


class ParseError(Exception):
    """Raised when the LLM response cannot be parsed into an Invoice."""


def parse_invoice(text: str, model: str = DEFAULT_MODEL) -> Invoice:
    """Parse raw invoice text into a validated Invoice object.

    Args:
        text: Plain text extracted from the invoice PDF.
        model: OpenAI model name (default: DEFAULT_MODEL).

    Returns:
        A populated Invoice instance.

    Raises:
        ParseError: If the API call fails, the model refuses, or the
            response cannot be validated against the schema.
        RuntimeError: If OPENAI_API_KEY is not set.
    """
    if not os.environ.get("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY environment variable is not set.")

    client = OpenAI()
    try:
        completion = client.beta.chat.completions.parse(
            model=model,
            temperature=0,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": f"Invoice text:\n\n{text}"},
            ],
            response_format=Invoice,
        )
    except Exception as exc:  # network, auth, rate limit, schema errors
        raise ParseError(f"OpenAI API call failed: {exc}") from exc

    message = completion.choices[0].message
    if getattr(message, "refusal", None):
        raise ParseError(f"Model refused to extract: {message.refusal}")

    invoice = message.parsed
    if invoice is None:
        raise ParseError("Model returned no parsable structured output.")
    return invoice
