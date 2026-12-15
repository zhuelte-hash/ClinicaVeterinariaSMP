"""Límite de bcrypt en bytes, compartido por esquemas y servicio de contraseñas."""
MAX_PASSWORD_BYTES = 72


def validate_password_bytes(value: str) -> str:
    if len(value.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError("La contraseña no puede superar 72 bytes UTF-8; las tildes y otros caracteres pueden ocupar varios bytes")
    return value
