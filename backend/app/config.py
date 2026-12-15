from functools import lru_cache
import os
from decimal import Decimal
from pathlib import Path
from tempfile import gettempdir
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    database_url: str = "postgresql://postgres:postgres@localhost:5432/fullstack_app"
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    app_name: str = "FullStack API"
    app_env: Literal["development", "test", "production"] = "development"
    debug: bool = False
    cors_origins: list[str] = Field(default_factory=list)
    appointment_tolerance_minutes: int = 15
    appointment_worker_interval_seconds: int = Field(default=30, ge=1, le=3600)
    worker_heartbeat_path: Path = Path(gettempdir()) / "clinic-worker-heartbeat"
    booking_url: str = "http://localhost:4200/reservar-cita"
    whatsapp_provider: Literal["manual", "meta", "twilio"] = "meta"
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_whatsapp_from: str = ""
    twilio_public_url: str = ""
    whatsapp_api_url: str = "https://graph.facebook.com/v21.0"
    whatsapp_phone_number_id: str | None = None
    whatsapp_access_token: str | None = None
    whatsapp_template_confirmed: str | None = None
    whatsapp_template_no_show: str | None = None
    purchase_whatsapp_number: str = ""
    purchase_delivery_cost: Decimal = Field(default=Decimal("10.00"), ge=0, max_digits=12, decimal_places=2)
    purchase_yape_holder: str = ""
    purchase_yape_phone: str = ""
    purchase_yape_qr_url: str = ""
    purchase_plin_holder: str = ""
    purchase_plin_phone: str = ""
    purchase_plin_qr_url: str = ""
    frontend_url: str = "http://localhost:4200"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_starttls: bool = True
    smtp_ssl: bool = False
    mail_from: str = ""
    whatsapp_app_secret: str = ""
    whatsapp_verify_token: str = ""
    login_lock_minutes: int = Field(default=15, ge=1, le=1440)

    @field_validator("cors_origins")
    @classmethod
    def validate_cors_origins(cls, values):
        result = []
        for value in values:
            origin = value.strip().rstrip("/")
            parsed = urlsplit(origin)
            if (parsed.scheme not in {"http", "https"} or not parsed.hostname
                    or parsed.username or parsed.password or parsed.path or parsed.query
                    or parsed.fragment or "*" in origin):
                raise ValueError("CORS_ORIGINS debe contener orígenes HTTP/HTTPS explícitos, sin rutas ni comodines")
            result.append(origin)
        return list(dict.fromkeys(result))

    @model_validator(mode="after")
    def production_configuration(self):
        if "booking_url" not in self.model_fields_set:
            self.booking_url = self.frontend_url.rstrip("/") + "/reservar-cita"
        if self.app_env == "production":
            if self.debug:
                raise ValueError("DEBUG debe ser false en producción")
            if len(self.secret_key) < 32 or self.secret_key.lower().startswith(("replace", "change", "example")):
                raise ValueError("Configura SECRET_KEY con un secreto aleatorio propio de al menos 32 caracteres")
            frontend = urlsplit(self.frontend_url)
            if frontend.path not in {"", "/"}:
                raise ValueError("FRONTEND_URL debe ser un origen HTTPS, sin ruta")
            for name, value in (("FRONTEND_URL", self.frontend_url), ("BOOKING_URL", self.booking_url)):
                parsed = urlsplit(value)
                if (parsed.scheme != "https" or not parsed.hostname or parsed.username
                        or parsed.password or parsed.query or parsed.fragment):
                    raise ValueError(f"{name} debe ser una URL HTTPS pública válida")
            if any(urlsplit(origin).scheme != "https" for origin in self.cors_origins):
                raise ValueError("Los orígenes CORS de producción deben usar HTTPS")
        return self

    @property
    def allowed_cors_origins(self) -> list[str]:
        frontend = urlsplit(self.frontend_url)
        origins = [f"{frontend.scheme}://{frontend.netloc}", *self.cors_origins]
        if self.app_env != "production":
            origins.extend(["http://localhost:4200", "http://127.0.0.1:4200"])
        return list(dict.fromkeys(origins))

@lru_cache
def get_settings() -> Settings:
    # El ejecutor de pruebas proporciona todo por entorno y no carga secretos locales.
    return Settings(_env_file=None) if os.getenv("APP_ENV") == "test" else Settings()
