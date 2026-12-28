"""The only part of the app that knows about AI providers."""

import logging

from app.ai import claude_provider, fake, ollama_provider
from app.ai.base import AIError, Analysis, Skill
from app.core.config import get_settings

__all__ = ["AIError", "Analysis", "Skill", "analyze"]

logger = logging.getLogger(__name__)

PROVIDERS = {
    "fake": fake.analyze,
    "ollama": ollama_provider.analyze,
    "claude": claude_provider.analyze,
}


def analyze(resume: str, job_description: str) -> Analysis:
    settings = get_settings()
    try:
        return PROVIDERS[settings.ai_provider](resume, job_description, settings)
    except AIError as error:
        logger.warning("%s request failed (%s)", settings.ai_provider, error.status_code)
        raise
    except Exception as error:
        # Log the kind of error only. Its message could contain the resume or the key.
        logger.warning("%s request failed: %s", settings.ai_provider, type(error).__name__)
        raise AIError("The AI service failed. Please try again.") from None
