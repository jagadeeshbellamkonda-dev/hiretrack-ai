"""Sample results without any AI. It ignores the job description."""

import re

from app.ai.base import Analysis, Skill
from app.core.config import Settings

# (skill, required)
SAMPLE_SKILLS = [
    ("Python", True),
    ("SQL", True),
    ("FastAPI", True),
    ("Docker", False),
    ("Communication", False),
]


def analyze(resume: str, job_description: str, settings: Settings) -> Analysis:
    skills = []
    for name, required in SAMPLE_SKILLS:
        found = re.search(rf"\b{name}\b", resume, re.IGNORECASE)
        skills.append(
            Skill(
                name=name,
                required=required,
                in_resume=bool(found),
                evidence=found.group() if found else "",
            )
        )
    return Analysis(
        skills=skills,
        bullets=[
            "Sample bullet: built a service that my team relied on.",
            "Sample bullet: cut report preparation time by 37%.",
            "Sample bullet: explained technical choices in plain language.",
        ],
    )
