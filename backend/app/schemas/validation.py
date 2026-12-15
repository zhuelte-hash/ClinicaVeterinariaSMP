"""Reglas comunes de entrada para cuentas públicas y altas/ediciones del personal."""
import re
from typing import Annotated

from pydantic import AfterValidator, BeforeValidator, EmailStr, StringConstraints

from app.passwords import validate_password_bytes


def normalize_name(value):
    return " ".join(value.split()) if isinstance(value, str) else value


def normalize_email(value):
    return value.strip().lower() if isinstance(value, str) else value


def empty_to_none(value):
    return (value.strip() or None) if isinstance(value, str) else value


def normalize_phone(value):
    if not isinstance(value, str):
        return value
    value = value.strip()
    if len(value) > 30 or not re.fullmatch(r"\+?[0-9 ()\-.]+", value):
        raise ValueError("Registra un teléfono válido de 9 a 15 dígitos")
    digits = re.sub(r"[^0-9]", "", value)
    if not re.fullmatch(r"[1-9][0-9]{8,14}", digits):
        raise ValueError("Registra un teléfono válido de 9 a 15 dígitos")
    return digits


PersonName = Annotated[str, StringConstraints(min_length=2, max_length=150), BeforeValidator(normalize_name)]
NormalizedEmail = Annotated[EmailStr, BeforeValidator(normalize_email)]
Phone = Annotated[str, BeforeValidator(normalize_phone)]
OptionalPhone = Annotated[Phone | None, BeforeValidator(empty_to_none)]
Password = Annotated[str, StringConstraints(min_length=8, max_length=72), AfterValidator(validate_password_bytes)]
