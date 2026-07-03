from pydantic import BaseModel, Field, field_validator
from typing import Optional


class UserCreate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=100)
    email: Optional[str] = Field(None, max_length=120)
    username: Optional[str] = Field(None, min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_]+$")
    password: Optional[str] = Field(None, min_length=6, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    age: Optional[int] = Field(None, ge=1, le=150)
    gender: Optional[str] = Field(None, max_length=20)
    face_encoding: Optional[str] = None


class FaceRegisterRequest(BaseModel):
    frames: list[str] = Field(..., min_length=3, max_length=10)
    full_name: str = Field(..., min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)


class UserLogin(BaseModel):
    username: str = Field(..., min_length=1, max_length=50)
    password: Optional[str] = Field(None, min_length=1, max_length=100)


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    username: str
    phone: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    is_active: bool

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class ComposeEmail(BaseModel):
    to: str = Field(..., min_length=3, max_length=254, description="Recipient email address")
    subject: str = Field(..., min_length=1, max_length=200)
    body: str = Field(..., min_length=1, max_length=100000)
    attachment_path: Optional[str] = Field(None, max_length=500)

    @field_validator("to")
    @classmethod
    def validate_email_format(cls, v: str) -> str:
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("Invalid email address format")
        return v


class EmailPreview(BaseModel):
    id: str
    from_addr: str = Field(..., alias="from_addr")
    subject: str
    body_preview: str
    date: Optional[str] = None


class VoiceCommand(BaseModel):
    text: str = Field(..., min_length=1, max_length=500)


class VoiceResponse(BaseModel):
    text: str
    action: str
    data: Optional[dict] = None


class PasswordChange(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=100)
    new_password: str = Field(..., min_length=6, max_length=100)
