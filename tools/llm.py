
import os
from typing import TypeVar

from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam
from pydantic import BaseModel, ValidationError

load_dotenv()

T = TypeVar("T", bound=BaseModel)


def _get_client() -> OpenAI:
    """Create the LLM client only when it is needed."""
    return OpenAI(
        base_url=os.getenv("LLM_BASE_URL"),
        api_key=os.getenv("LLM_API_KEY") or "not-set",
    )


def ask_structured(prompt: str, schema: type[T], retries: int = 3) -> T:
    """Ask the LLM for JSON matching schema; validate and retry on failure."""

    model = os.getenv("LLM_MODEL") or os.getenv("OPENAI_MODEL")

    if not model:
        raise ValueError(
            "LLM_MODEL or OPENAI_MODEL environment variable is not set."
        )

    messages: list[ChatCompletionMessageParam] = [
        {
            "role": "system",
            "content": (
                "Reply with ONLY valid JSON matching this JSON schema, "
                "no extra text:\n"
                f"{schema.model_json_schema()}"
            ),
        },
        {"role": "user", "content": prompt},
    ]

    last_error = None

    for _ in range(retries):
        reply = _get_client().chat.completions.create(
            model=model,
            messages=messages,
            response_format={"type": "json_object"},
        )

        text = reply.choices[0].message.content or ""

        try:
            return schema.model_validate_json(text)

        except ValidationError as e:
            last_error = e

            messages.append(
                {"role": "assistant", "content": text}
            )

            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"That was invalid: {e}\n"
                        "Return corrected JSON only."
                    ),
                }
            )

    raise ValueError(
        f"LLM failed to return valid output after {retries} tries: "
        f"{last_error}"
    )
