from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.schemas.user import UsuarioRead
from app.schemas.validation import NormalizedEmail, OptionalPhone, Password, PersonName


class LoginRequest(BaseModel):
    identifier: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    password: str = Field(min_length=1)


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: Password


class ClientRegisterRequest(BaseModel):
    nombre: PersonName
    correo: NormalizedEmail
    password: Password
    telefono: OptionalPhone = None


class TokenPayload(BaseModel):
    user_id: int
    version: int = 0


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UsuarioRead
    verification_required: bool = False


class EmailRequest(BaseModel):
    correo: NormalizedEmail


class VerifyEmailRequest(EmailRequest):
    codigo: str = Field(pattern=r"^\d{6}$")


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=32, max_length=200)
    password: Password


class OwnProfileUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    nombre: PersonName
    telefono: OptionalPhone = None
    direccion: str | None = Field(default=None, max_length=255)

    @field_validator("direccion")
    @classmethod
    def empty_contact(cls, value):
        return value or None
