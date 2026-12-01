"""Edición HTTP de próxima vacuna e invalidación inmediata de avisos obsoletos."""
import datetime as dt

import pytest
from sqlalchemy import select

from test_admin_clinical_flows import clinic
from test_priority_stories import operations
from test_manual_whatsapp import manual
from test_vaccine_record_flow import legacy_record
from app.models.clinic import AplicacionPreventiva, ProcesoAtencion
from app.models.operations import MensajeSalida, Sucursal
from app.models.user import Usuario
from app.services.access_service import now
from app.services.policy_service import ZONE


def setup_vaccine(operations):
    http, db, headers, *_ = operations
    owner = db.get(Usuario, 1)
    owner.correo_verificado = True
    owner.cliente.telefono = "999888777"
    process = legacy_record(db)
    result = http.post(f"/portal/veterinario/atenciones/{process.id}/vacuna-desde-ficha", headers=headers[2])
    assert result.status_code == 200, result.text
    application = db.get(AplicacionPreventiva, result.json()["id"])
    endpoint = f"/portal/veterinario/atenciones/{process.id}/preventivos/{application.id}/proxima-fecha"
    scheduled = http.post("/admin/operaciones/automatizaciones", headers=headers[4], json={})
    assert scheduled.status_code == 200, scheduled.text
    message = db.scalar(select(MensajeSalida).where(MensajeSalida.evento == "vacuna", MensajeSalida.entidad_id == application.id))
    assert message is not None
    return endpoint, application, message


@pytest.mark.parametrize("state", ["pendiente", "pendiente_manual", "error", "pendiente_configuracion"])
def test_date_change_cancels_pending_notice_and_prepares_one_for_new_date(operations, manual, state):
    http, db, headers, *_ = operations
    endpoint, application, old = setup_vaccine(operations)
    old.estado = state
    old.proximo_intento = now() + dt.timedelta(hours=1)
    db.commit()
    date = application.proxima_fecha - dt.timedelta(days=1)
    result = http.patch(endpoint, headers=headers[2], json={"proxima_fecha": date.isoformat()})
    assert result.status_code == 200, result.text
    assert result.json()["proxima_fecha"] == date.isoformat()
    assert old.estado == "cancelado" and old.proximo_intento is None
    assert "fecha" in old.error
    stale = http.post(f"/operaciones/comunicaciones/manuales/{old.id}/preparar", headers=headers[2], json={})
    assert stale.status_code == 409, stale.text
    for _ in range(2):
        assert http.post("/admin/operaciones/automatizaciones", headers=headers[4], json={}).status_code == 200
    messages = db.scalars(select(MensajeSalida).where(MensajeSalida.evento == "vacuna", MensajeSalida.entidad_id == application.id)).all()
    assert len(messages) == 2
    fresh = next(item for item in messages if item.id != old.id)
    prepared = http.post(f"/operaciones/comunicaciones/manuales/{fresh.id}/preparar", headers=headers[2], json={})
    assert prepared.status_code == 200, prepared.text
    assert date.isoformat() in prepared.json()["contenido"]
    assert prepared.json()["destinatario"] == "51999888777"


@pytest.mark.parametrize("state", ["gestionado_manual", "enviado", "entregado", "leido"])
def test_date_change_preserves_managed_and_delivered_history(operations, manual, state):
    http, db, headers, *_ = operations
    endpoint, application, message = setup_vaccine(operations)
    message.estado = state
    message.enviado_en = now()
    db.commit()
    snapshot = (message.contenido, message.destinatario, message.enviado_en)
    date = application.proxima_fecha + dt.timedelta(days=1)
    assert http.patch(endpoint, headers=headers[2], json={"proxima_fecha": date.isoformat()}).status_code == 200
    assert message.estado == state
    assert (message.contenido, message.destinatario, message.enviado_en) == snapshot


def test_same_date_is_noop_and_removing_date_stops_reminders(operations, manual):
    http, db, headers, *_ = operations
    endpoint, application, message = setup_vaccine(operations)
    original = application.proxima_fecha.isoformat()
    assert http.patch(endpoint, headers=headers[2], json={"proxima_fecha": original}).status_code == 200
    assert message.estado == "pendiente_manual"
    assert http.patch(endpoint, headers=headers[2], json={"proxima_fecha": None}).status_code == 200
    assert message.estado == "cancelado" and application.proxima_fecha is None
    result = http.post("/admin/operaciones/automatizaciones", headers=headers[4], json={})
    assert result.status_code == 200 and result.json()["mensajes_preparados"] == 0


@pytest.mark.parametrize("payload,status", [({}, 422), ({"proxima_fecha": "invalida"}, 422), ({"proxima_fecha": "2020-01-01"}, 409), ({"proxima_fecha": None, "producto": "Cambio no permitido"}, 422)])
def test_invalid_dates_leave_application_and_notice_unchanged(operations, manual, payload, status):
    http, db, headers, *_ = operations
    endpoint, application, message = setup_vaccine(operations)
    original = application.proxima_fecha
    result = http.patch(endpoint, headers=headers[2], json=payload)
    assert result.status_code == status, result.text
    assert application.proxima_fecha == original and message.estado == "pendiente_manual"


@pytest.mark.parametrize("role,status", [(1, 403), (3, 404)])
def test_only_authorized_veterinarian_can_change_date(operations, manual, role, status):
    http, db, headers, *_ = operations
    endpoint, application, message = setup_vaccine(operations)
    assert http.patch(endpoint, headers=headers[role], json={"proxima_fecha": None}).status_code == status
    assert application.proxima_fecha is not None and message.estado == "pendiente_manual"


def test_cross_branch_and_wrong_process_are_rejected(operations, manual):
    http, db, headers, *_ = operations
    endpoint, application, message = setup_vaccine(operations)
    other = legacy_record(db)
    wrong = f"/portal/veterinario/atenciones/{other.id}/preventivos/{application.id}/proxima-fecha"
    assert http.patch(wrong, headers=headers[2], json={"proxima_fecha": None}).status_code == 404
    db.add(Sucursal(id=2, nombre="Otra sede"))
    db.get(Usuario, 1).sucursal_id = 2
    db.commit()
    assert http.patch(endpoint, headers=headers[2], json={"proxima_fecha": None}).status_code == 404
    assert application.proxima_fecha is not None and message.estado == "pendiente_manual"


def test_outside_window_waits_and_cancelled_process_cannot_be_edited(operations, manual):
    http, db, headers, *_ = operations
    endpoint, application, message = setup_vaccine(operations)
    date = now().astimezone(ZONE).date() + dt.timedelta(days=31)
    assert http.patch(endpoint, headers=headers[2], json={"proxima_fecha": date.isoformat()}).status_code == 200
    result = http.post("/admin/operaciones/automatizaciones", headers=headers[4], json={})
    assert result.status_code == 200 and result.json()["mensajes_preparados"] == 0
    db.get(ProcesoAtencion, application.proceso_id).estado = "cancelada"
    db.commit()
    assert http.patch(endpoint, headers=headers[2], json={"proxima_fecha": None}).status_code == 409
    assert application.proxima_fecha == date


def test_returning_to_original_date_recovers_cancelled_notice_without_duplicates(operations, manual):
    http, db, headers, *_ = operations
    endpoint, application, original = setup_vaccine(operations)
    first_date = application.proxima_fecha.isoformat()
    next_date = (application.proxima_fecha - dt.timedelta(days=1)).isoformat()
    assert http.patch(endpoint, headers=headers[2], json={"proxima_fecha": next_date}).status_code == 200
    assert http.post("/admin/operaciones/automatizaciones", headers=headers[4], json={}).status_code == 200
    assert http.patch(endpoint, headers=headers[2], json={"proxima_fecha": first_date}).status_code == 200
    for _ in range(2):
        assert http.post("/admin/operaciones/automatizaciones", headers=headers[4], json={}).status_code == 200
    messages = db.scalars(select(MensajeSalida).where(MensajeSalida.evento == "vacuna", MensajeSalida.entidad_id == application.id)).all()
    assert len(messages) == 2
    assert original.estado == "pendiente_manual" and original.error is None
    assert all(message.estado == "cancelado" for message in messages if message.id != original.id)
    prepared = http.post(f"/operaciones/comunicaciones/manuales/{original.id}/preparar", headers=headers[2], json={})
    assert prepared.status_code == 200 and first_date in prepared.json()["contenido"]
