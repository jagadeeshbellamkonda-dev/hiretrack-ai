"""The shape of the JSON that goes in and out of the auth endpoints."""

from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
)

# Lowercased, so Asha@mail.com and asha@mail.com are the same account.
Email = Annotated[EmailStr, AfterValidator(str.lower)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class SignupRequest(BaseModel):
    name: Name
    email: Email
    password: str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def fits_bcrypt(cls, value: str) -> str:
        if len(value.encode()) > 72:
            raise ValueError("Password must be 72 bytes or shorter")
        return value


class LoginRequest(BaseModel):
    email: Email
    password: str


class UserResponse(BaseModel):
    """Has no password_hash field, so the API can never send it out."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
