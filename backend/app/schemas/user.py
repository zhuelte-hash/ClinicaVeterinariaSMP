from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

from app.models.user import TipoUsuario
from app.schemas.validation import NormalizedEmail, OptionalPhone, Password, PersonName, Phone


class UsuarioBase(BaseModel):
    nombre: str = Field(min_length=2, max_length=150)
    correo: str = Field(min_length=3, max_length=254)
    tipo: TipoUsuario

    @field_validator("nombre")
    @classmethod
    def normalizar_nombre(cls, value: str) -> str:
        return " ".join(value.split())

    @field_validator("correo")
    @classmethod
    def normalizar_correo(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized.count("@") != 1 or normalized.startswith("@") or normalized.endswith("@"):
            raise ValueError("Debe ser un correo válido")
        return normalized


class UsuarioCreate(UsuarioBase):
    nombre: PersonName
    correo: NormalizedEmail
    contrasena: Password
    telefono: OptionalPhone = None
    direccion: str | None = Field(default=None, max_length=255)
    colegiatura: str | None = Field(default=None, max_length=50)
    especialidad: str | None = Field(default=None, max_length=100)
    sucursal_id: int = Field(default=1, ge=1)

    @field_validator("colegiatura", "especialidad", "direccion", mode="before")
    @classmethod
    def strip_profile(cls, value):
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def validate_veterinarian_profile(self) -> Self:
        if self.tipo == TipoUsuario.VETERINARIO and not self.colegiatura:
            raise ValueError("La colegiatura es obligatoria para un veterinario")
        return self


class UsuarioUpdate(BaseModel):
    nombre: PersonName | None = None
    correo: NormalizedEmail | None = None
    contrasena: Password | None = None
    tipo: TipoUsuario | None = None
    telefono: OptionalPhone = None
    direccion: str | None = Field(default=None, max_length=255)
    colegiatura: str | None = Field(default=None, max_length=50)
    especialidad: str | None = Field(default=None, max_length=100)
    sucursal_id: int | None = Field(default=None, ge=1)

    @field_validator("correo")
    @classmethod
    def normalizar_correo(cls, value: EmailStr | None) -> str | None:
        return str(value).lower() if value is not None else None

    @field_validator("colegiatura", "especialidad", "direccion", mode="before")
    @classmethod
    def strip_profile(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("colegiatura")
    @classmethod
    def nonempty_license(cls, value):
        if not value:
            raise ValueError("La colegiatura no puede estar vacía")
        return value

    @model_validator(mode="after")
    def rechazar_nulos_explicitos(self) -> Self:
        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} no puede ser nulo")
        return self


class UsuarioRead(UsuarioBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    telefono: str | None = None
    direccion: str | None = None
    colegiatura: str | None = None
    especialidad: str | None = None
    activo: bool = True
    correo_verificado: bool = True
    sucursal_id: int = 1


class UsuarioLogin(BaseModel):
    correo: NormalizedEmail
    contrasena: str


class VeterinarianClientCreate(BaseModel):
    nombre: PersonName
    correo: NormalizedEmail
    contrasena: Password | None = None
    telefono: Phone
    direccion: str | None = Field(default=None, max_length=255)


class VeterinarianClientUpdate(BaseModel):
    nombre: PersonName
    correo: NormalizedEmail
    contrasena: Password | None = None
    telefono: Phone
    direccion: str = Field(default="", max_length=255)
