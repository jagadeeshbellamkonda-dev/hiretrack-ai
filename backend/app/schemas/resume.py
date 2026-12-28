"""The shape of the JSON that goes in and out of the resume endpoints."""

from pydantic import BaseModel, ConfigDict


class ResumeText(BaseModel):
    content: str


class ResumeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    content: str
