"""The shape of what goes in and out of the dashboard endpoint."""

from datetime import timedelta

from pydantic import AwareDatetime, BaseModel, model_validator

from app.models import Stage
from app.schemas.application import UtcDatetime

# A week is 7 days, give or take an hour when the clocks change.
LONGEST_RANGE = timedelta(days=8)


class WeekRange(BaseModel):
    """From start up to, but not including, end. Both need a timezone."""

    start: AwareDatetime
    end: AwareDatetime

    @model_validator(mode="after")
    def check_range(self):
        if self.end <= self.start:
            raise ValueError("The end must be after the start")
        if self.end - self.start > LONGEST_RANGE:
            raise ValueError("The range cannot be longer than 8 days")
        return self


class WeekInterview(BaseModel):
    id: int
    company: str
    role: str
    round: str | None
    scheduled_at: UtcDatetime


class DashboardResponse(BaseModel):
    stages: dict[Stage, int]
    sent: int
    replies: int
    # None when nothing has been sent, because 0 would mean "no replies".
    response_rate: int | None
    interviews: list[WeekInterview]
