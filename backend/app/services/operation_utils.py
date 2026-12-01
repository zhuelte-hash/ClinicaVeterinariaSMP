import datetime as dt
import enum
from decimal import Decimal

from sqlalchemy import inspect, select


def branch_id(db):
    return getattr(db, "info", {}).get("sucursal_id", 1)


def veterinarian_process_access(veterinarian_id):
    from app.models.clinic import ProcesoAtencion
    from app.models.operations import DerivacionClinica
    referrals = select(DerivacionClinica.proceso_id).where(
        DerivacionClinica.receptor_id == veterinarian_id,
        DerivacionClinica.estado == "aceptada",
    )
    return (
        ProcesoAtencion.cita.has(veterinario_id=veterinarian_id)
        | ProcesoAtencion.proceso_medico.has(veterinario_id=veterinarian_id)
        | ProcesoAtencion.id.in_(referrals)
    )


def process_in_branch(db):
    from app.models.clinic import Cita, Mascota, ProcesoAtencion
    from app.models.user import Cliente, Usuario
    return ProcesoAtencion.cita_id.in_(select(Cita.id).where(Cita.sucursal_id == branch_id(db))) | (
        ProcesoAtencion.cita_id.is_(None) & ProcesoAtencion.mascota.has(
            Mascota.cliente.has(Cliente.usuario.has(Usuario.sucursal_id == branch_id(db)))))


def row_data(item, exclude=()):
    return {column.key: getattr(item, column.key) for column in inspect(type(item)).columns if column.key not in exclude and column.key not in {"contrasena", "secreto_hash", "token_hash", "documento", "comprobante"}}


def json_value(value):
    if isinstance(value, (list, tuple)):
        return [json_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): json_value(item) for key, item in value.items()}
    if isinstance(value, enum.Enum):
        return value.value
    if isinstance(value, (dt.datetime, dt.date, dt.time)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    return value if isinstance(value, (str, int, float, bool, type(None))) else None
