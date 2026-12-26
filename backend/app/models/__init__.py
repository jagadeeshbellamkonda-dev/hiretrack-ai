"""Importing every model here registers all five tables with Base."""

from app.models.application import Application, Stage
from app.models.interview import Interview
from app.models.match import Match
from app.models.resume import Resume
from app.models.user import User

__all__ = ["Application", "Interview", "Match", "Resume", "Stage", "User"]
