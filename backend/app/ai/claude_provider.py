"""Claude, through Anthropic's API."""

import anthropic

from app.ai.base import SYSTEM_PROMPT, AIError, Analysis, user_message
from app.core.config import Settings

DEFAULT_MODEL = "claude-opus-5-6"
MAX_TOKENS = 16_000
TIMEOUT_SECONDS = 30
UNUSABLE = "Claude did not return a usable answer (it may have declined). Please try again."


def analyze(resume: str, job_description: str, settings: Settings) -> Analysis:
    api_key = settings.anthropic_api_key.get_secret_value().strip()
    if not api_key:
        raise AIError("Claude is not set up: ANTHROPIC_API_KEY is missing in backend/.env.", 503)

    try:
        client = anthropic.Anthropic(api_key=api_key, timeout=TIMEOUT_SECONDS, max_retries=0)
        response = client.messages.parse(
            model=settings.ai_model or DEFAULT_MODEL,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message(resume, job_description)}],
            output_config={"effort": "low"},
            output_format=Analysis,
        )
    # A timeout is also a connection error, so it must be caught first.
    except anthropic.APITimeoutError:
        raise AIError("Claude took too long to answer. Please try again.", 504) from None
    except anthropic.APIConnectionError:
        raise AIError("Could not reach Claude. Check your internet connection.", 503) from None
    except anthropic.AuthenticationError:
        raise AIError("Claude rejected the API key. Check ANTHROPIC_API_KEY.", 503) from None
    except anthropic.APIStatusError as error:
        raise AIError(
            f"Claude returned an error ({error.status_code}). Please try again."
        ) from None
    except ValueError:  # The answer did not match the shape.
        raise AIError(UNUSABLE) from None

    if response.stop_reason == "refusal":
        raise AIError("Claude declined this request.")
    if response.stop_reason != "end_turn" or response.parsed_output is None:
        raise AIError(UNUSABLE)
    return response.parsed_output
