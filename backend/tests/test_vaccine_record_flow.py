"""Regresión: ficha de vacunación → aplicación preventiva → aviso manual."""
import datetime as dt

import pytest
from sqlalchemy import select

from test_admin_clinical_flows import clinic
from test_priority_stories import operations
from test_manual_whatsapp import manual
from app.models.clinic import AplicacionPreventiva, Cita, FichaClinica, ProcesoAtencion, ProcesoAtencionMedica
from app.models.operations import MensajeSalida, Sucursal
from app.models.user import Usuario
from app.services.access_service import now
from app.services.policy_service import ZONE


BASE = "/portal/veterinario"


@pytest.mark.parametrize("close_by_status", [False, True])
def test_walk_in_vaccine_creates_one_application_and_one_usable_notice(operations, manual, close_by_status):
    http, db, headers, *_ = operations
    owner = db.get(Usuario, 1)
    owner.cliente.telefono = "999888777"
    owner.correo_verificado = True
    db.commit()
    started = http.post(f"{BASE}/atenciones/iniciar", headers=headers[2], json={"mascota_id": 1, "servicio_id": 1, "motivo": "Vacunación de prueba"})
    assert started.status_code == 201, started.text
    appointment_id = started.json()["id"]
    date = now().astimezone(ZONE).date() + dt.timedelta(days=2)
    text = "Vacuna de prueba, dosis 1, lote TEST-001. " + "Detalle completo. " * 20
    saved = http.patch(f"{BASE}/solicitudes/{appointment_id}/atencion", headers=headers[2], json={
        "estado": "en_atencion", "vacunas": text, "proxima_fecha_control": date.isoformat(), "observaciones": "Sin reacción en esta prueba",
    })
    assert saved.status_code == 200, saved.text
    process_id = saved.json()["id"]
    assert db.scalar(select(AplicacionPreventiva).where(AplicacionPreventiva.proceso_id == process_id)) is None
    if close_by_status:
        url = f"{BASE}/atenciones/{process_id}/estado"
    else:
        url = f"{BASE}/solicitudes/{appointment_id}/atencion"
    closed = http.patch(url, headers=headers[2], json={"estado": "cerrada"})
    assert closed.status_code == 200, closed.text
    applications = db.scalars(select(AplicacionPreventiva).where(AplicacionPreventiva.proceso_id == process_id)).all()
    assert len(applications) == 1
    vaccine = applications[0]
    assert vaccine.proxima_fecha == date and vaccine.veterinario_id == 2
    assert vaccine.fecha_aplicacion == now().astimezone(ZONE).date()
    assert vaccine.producto == text.strip()[:150] and text.strip() in vaccine.observaciones
    assert vaccine.lote is None  # El texto libre no se convierte en datos inventados.
    recovery = f"{BASE}/atenciones/{process_id}/vacuna-desde-ficha"
    assert http.post(recovery, headers=headers[2]).json()["id"] == vaccine.id
    for _ in range(2):
        result = http.post("/admin/operaciones/automatizaciones", headers=headers[4], json={})
        assert result.status_code == 200, result.text
    messages = db.scalars(select(MensajeSalida).where(MensajeSalida.evento == "vacuna", MensajeSalida.entidad_id == vaccine.id)).all()
    assert len(messages) == 1
    prepared = http.post(f"/operaciones/comunicaciones/manuales/{messages[0].id}/preparar", headers=headers[2], json={})
    assert prepared.status_code == 200, prepared.text
    assert prepared.json()["destinatario"] == "51999888777"
    assert date.isoformat() in prepared.json()["contenido"] and "Luna" in prepared.json()["contenido"]


def legacy_record(db, *, vaccine="Vacuna de prueba", state="cerrada"):
    # Ficha ya guardada, sin cita, como las que no generaban recordatorios.
    process = ProcesoAtencion(mascota_id=1, tipo="medica", estado=state, proxima_fecha_control=now().astimezone(ZONE).date() + dt.timedelta(days=2))
    db.add(process)
    db.flush()
    db.add(ProcesoAtencionMedica(proceso_id=process.id, veterinario_id=2))
    db.flush()
    db.add(FichaClinica(proceso_medico_id=process.id, vacunas=vaccine))
    db.commit()
    return process


def test_recover_existing_record_without_appointment_is_idempotent(operations):
    http, db, headers, *_ = operations
    process = legacy_record(db)
    url = f"{BASE}/atenciones/{process.id}/vacuna-desde-ficha"
    first = http.post(url, headers=headers[2])
    assert first.status_code == 200, first.text
    second = http.post(url, headers=headers[2])
    assert second.status_code == 200 and second.json()["id"] == first.json()["id"]
    assert first.json()["proxima_fecha"] == process.proxima_fecha_control.isoformat()
    assert db.get(ProcesoAtencion, process.id).cita_id is None
    assert len(db.scalars(select(Cita)).all()) == 2
    assert len(db.scalars(select(AplicacionPreventiva)).all()) == 1


@pytest.mark.parametrize("role,status", [(1, 403), (3, 404)])
def test_recovery_requires_authorized_veterinarian(operations, role, status):
    http, db, headers, *_ = operations
    process = legacy_record(db)
    response = http.post(f"{BASE}/atenciones/{process.id}/vacuna-desde-ficha", headers=headers[role])
    assert response.status_code == status, response.text
    assert db.scalar(select(AplicacionPreventiva)) is None


def test_recovery_cannot_cross_branches(operations):
    http, db, headers, *_ = operations
    process = legacy_record(db)
    db.add(Sucursal(id=2, nombre="Otra sede"))
    db.get(Usuario, 1).sucursal_id = 2
    db.commit()
    assert http.post(f"{BASE}/atenciones/{process.id}/vacuna-desde-ficha", headers=headers[2]).status_code == 404
    assert db.scalar(select(AplicacionPreventiva)) is None


@pytest.mark.parametrize("vaccine,state", [(None, "cerrada"), ("  ", "cerrada"), ("Vacuna", "en_atencion"), ("Vacuna", "cancelada")])
def test_recovery_rejects_missing_vaccine_or_unfinished_record(operations, vaccine, state):
    http, db, headers, *_ = operations
    process = legacy_record(db, vaccine=vaccine, state=state)
    response = http.post(f"{BASE}/atenciones/{process.id}/vacuna-desde-ficha", headers=headers[2])
    assert response.status_code == 409, response.text
    assert db.scalar(select(AplicacionPreventiva)) is None
