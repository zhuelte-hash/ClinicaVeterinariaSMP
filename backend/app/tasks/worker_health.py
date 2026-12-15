"""Comprueba que el worker ha completado un ciclo recientemente."""
import time

from app.config import get_settings


def worker_is_healthy(settings=None):
    settings = settings or get_settings()
    try:
        age = time.time() - settings.worker_heartbeat_path.stat().st_mtime
    except OSError:
        return False
    return 0 <= age <= max(120, settings.appointment_worker_interval_seconds * 3)


if __name__ == "__main__":
    raise SystemExit(0 if worker_is_healthy() else 1)
