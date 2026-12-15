"""Fecha de negocio independiente de la zona horaria del sistema operativo."""
import datetime as dt
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("America/Lima")


def now():
    return dt.datetime.now(dt.timezone.utc)


def business_date():
    return now().astimezone(ZONE).date()
