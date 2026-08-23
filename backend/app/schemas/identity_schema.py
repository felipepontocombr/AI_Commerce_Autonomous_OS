from pydantic import BaseModel
from pydantic import EmailStr
from pydantic import Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=256)
    full_name: str = Field(min_length=2, max_length=255)
    organization_name: str = Field(min_length=2, max_length=255)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=32, max_length=512)


class MemberUpdateRequest(BaseModel):
    role: str | None = Field(default=None, pattern="^(OWNER|ADMIN|MEMBER)$")
    status: str | None = Field(default=None, pattern="^(ACTIVE|DISABLED)$")


class OrganizationSwitchRequest(BaseModel):
    organization_id: str = Field(min_length=4, max_length=128)


class InvitationCreateRequest(BaseModel):
    email: EmailStr
    role: str = Field(default="MEMBER", pattern="^(ADMIN|MEMBER)$")


class InvitationAcceptNewUserRequest(BaseModel):
    token: str = Field(min_length=32, max_length=512)
    full_name: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=10, max_length=256)


class InvitationAcceptExistingRequest(BaseModel):
    token: str = Field(min_length=32, max_length=512)
