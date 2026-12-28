"""A model running on your own computer, through Ollama."""

import httpx
import ollama

from app.ai.base import SYSTEM_PROMPT, AIError, Analysis, user_message
from app.core.config import Settings

DEFAULT_MODEL = "qwen2.5:7b"
CONTEXT_TOKENS = 8192
TIMEOUT_SECONDS = 120
# Ollama silently drops text that does not fit in the context, so we stop first.
MAX_INPUT_CHARS = 18_000


def analyze(resume: str, job_description: str, settings: Settings) -> Analysis:
    total = len(resume) + len(job_description)
    if total > MAX_INPUT_CHARS:
        raise AIError(
            f"The resume and job description together are {total:,} characters. The local "
            f"model can take {MAX_INPUT_CHARS:,}. Please shorten one of them and try again.",
            422,
        )

    model = settings.ai_model or DEFAULT_MODEL
    try:
        client = ollama.Client(host=settings.ollama_host, timeout=TIMEOUT_SECONDS)
        response = client.chat(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message(resume, job_description)},
            ],
            format=Analysis.model_json_schema(),
            options={"temperature": 0, "num_ctx": CONTEXT_TOKENS},
        )
        # "length" means the answer was cut off.
        if response.done_reason == "length":
            raise ValueError("cut off")
        return Analysis.model_validate_json(response.message.content or "")
    except httpx.TimeoutException:
        raise AIError("Ollama took too long to answer. Please try again.", 504) from None
    except (ConnectionError, httpx.HTTPError):
        raise AIError("Could not reach Ollama. Check that it is running.", 503) from None
    except ollama.ResponseError as error:
        if error.status_code == 404:
            raise AIError(
                f"Ollama does not have the model {model}. Run: ollama pull {model}", 503
            ) from None
        raise AIError("Ollama returned an error. Please try again.") from None
    except ValueError:
        raise AIError("The model did not return a usable answer. Please try again.") from None
