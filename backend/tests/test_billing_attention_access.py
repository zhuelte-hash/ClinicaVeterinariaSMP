"""El cierre y el cobro comparten la asignación profesional de la atención."""
import datetime as dt
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from test_admin_clinical_flows import clinic
from test_priority_stories import operations
from app.models.clinic import Cita, EstadoCita, EstadoProcesoAtencion, OrdenCobro, ProcesoAtencion, Producto, Servicio, ServicioEstetica, TipoEstetica
from app.models.operations import OrdenPendiente, Sucursal
from app.models.user import Cliente, TipoUsuario, Usuario


def attention(operations, mode="medical"):
    http, db, headers, *_ = operations
    appointment = db.get(Cita, 1)
    appointment.estado = EstadoCita.CONFIRMADA
    if mode == "aesthetic":
        service = Servicio(codigo="bano-prueba", nombre="Baño simple", precio_referencial=25, duracion_estimada_min=30)
        db.add(service)
        db.flush()
        db.add(ServicioEstetica(servicio_id=service.id, tipo_estetica=TipoEstetica.BANO_SIMPLE))
        appointment.servicio_id = service.id
    db.commit()
    response = http.post("/portal/veterinario/solicitudes/1/atencion/iniciar", headers=headers[2])
    assert response.status_code == 201, response.text
    identifier = response.json()["id"]
    actor = 2
    if mode in {"referral", "pending_referral", "rejected_referral"}:
        response = http.post(f"/portal/veterinario/atenciones/{identifier}/derivaciones", headers=headers[2], json={"receptor_id": 3, "motivo": "Continuación por especialista"})
        assert response.status_code == 201, response.text
        if mode != "pending_referral":
            answer = http.post(f"/portal/veterinario/derivaciones/{response.json()['id']}/responder", headers=headers[3], json={"aceptar": mode == "referral", "respuesta": "Respuesta del especialista"})
            assert answer.status_code == 200, answer.text
        actor = 3
    elif mode == "reassigned":
        db.get(Cita, 1).veterinario_id = 3
        db.commit()
        actor = 3
    return identifier, actor


def order_payload(db, process_id, client=1):
    process = db.get(ProcesoAtencion, process_id)
    return {"cliente_id": client, "proceso_id": process_id, "detalles": [{"servicio_id": process.cita.servicio_id, "cantidad": 1}], "clave_idempotencia": str(uuid4())}


@pytest.mark.parametrize("mode", ["medical", "aesthetic", "referral", "reassigned"])
def test_authorized_professional_can_close_and_generate_a_single_order(operations, mode):
    http, db, headers, _, product = operations
    process_id, actor = attention(operations, mode)
    url = f"/portal/veterinario/atenciones/{process_id}/estado"
    response = http.patch(url, headers=headers[actor], json={"estado": "cerrada"})
    assert response.status_code == 200, response.text
    assert db.get(ProcesoAtencion, process_id).estado == EstadoProcesoAtencion.CERRADA
    assert db.get(Cita, 1).estado == EstadoCita.ATENDIDA
    order = db.scalar(select(OrdenPendiente).where(OrdenPendiente.proceso_id == process_id))
    assert order and order.cliente_id == 1 and order.creador_id == actor
    assert order.estado == "pendiente" and len(order.detalles) == 1
    assert db.get(Producto, product).stock_actual == 10
    assert db.scalar(select(func.count()).select_from(OrdenCobro)) == 0
    assert http.patch(url, headers=headers[actor], json={"estado": "cerrada"}).status_code == 409
    assert db.scalar(select(func.count()).select_from(OrdenPendiente)) == 1
    if mode == "referral":
        assert db.get(Cita, 1).veterinario_id == 2
        assert db.get(ProcesoAtencion, process_id).proceso_medico.veterinario_id == 2


@pytest.mark.parametrize("mode", ["medical", "aesthetic", "referral", "reassigned"])
def test_authorized_attention_can_be_selected_and_billed_before_closure(operations, mode):
    http, db, headers, *_ = operations
    process_id, actor = attention(operations, mode)
    listing = http.get("/operaciones/atenciones", headers=headers[actor], params={"cliente_id": 1})
    assert listing.status_code == 200, listing.text
    assert process_id in {row["id"] for row in listing.json()}
    response = http.post("/operaciones/ordenes", headers=headers[actor], json=order_payload(db, process_id))
    assert response.status_code == 201, response.text
    assert response.json()["proceso_id"] == process_id
    assert http.patch(f"/portal/veterinario/atenciones/{process_id}/estado", headers=headers[actor], json={"estado": "cerrada"}).status_code == 200
    assert db.scalar(select(func.count()).select_from(OrdenPendiente)) == 1


@pytest.mark.parametrize("mode", ["medical", "aesthetic", "reassigned"])
@pytest.mark.parametrize("save_draft", [False, True])
def test_evaluation_form_saves_fields_and_closes_with_one_order(operations, mode, save_draft):
    http, db, headers, *_ = operations
    process_id, actor = attention(operations, mode)
    payload = {
        "estado": "cerrada", "motivo_consulta": "baño", "anamnesis": "Seguimiento registrado",
        "observaciones": "Evaluación guardada desde el formulario", "historial_alergias": "ninguna",
        "diagnostico": "", "tratamiento": "", "peso": None, "temperatura": None,
        "medicamentos": "", "procedimientos": "", "examenes_resultados": "",
        "proxima_fecha_control": (dt.date.today() + dt.timedelta(days=7)).isoformat(),
    }
    url = "/portal/veterinario/solicitudes/1/atencion"
    if save_draft:
        response = http.patch(url, headers=headers[actor], json={**payload, "estado": "en_atencion"})
        assert response.status_code == 200, response.text
        assert response.json()["estado"] == "en_atencion"
        assert db.scalar(select(func.count()).select_from(OrdenPendiente)) == 0
    response = http.patch(url, headers=headers[actor], json=payload)
    assert response.status_code == 200, response.text
    record = response.json()
    assert record["id"] == process_id and record["estado"] == "cerrada"
    for field in ("motivo_consulta", "anamnesis", "observaciones", "proxima_fecha_control"):
        assert record[field] == payload[field]
    assert db.get(Cita, 1).estado == EstadoCita.ATENDIDA
    assert db.scalar(select(func.count()).select_from(OrdenPendiente).where(OrdenPendiente.proceso_id == process_id)) == 1
    assert db.scalar(select(func.count()).select_from(OrdenCobro)) == 0


@pytest.mark.parametrize("mode", ["medical", "pending_referral", "rejected_referral"])
def test_unassigned_professional_cannot_select_bill_or_close_attention(operations, mode):
    http, db, headers, *_ = operations
    process_id, _ = attention(operations, mode)
    listing = http.get("/operaciones/atenciones", headers=headers[3], params={"cliente_id": 1})
    assert process_id not in {row["id"] for row in listing.json()}
    response = http.post("/operaciones/ordenes", headers=headers[3], json=order_payload(db, process_id))
    assert response.status_code == 403, response.text
    assert http.patch(f"/portal/veterinario/atenciones/{process_id}/estado", headers=headers[3], json={"estado": "cerrada"}).status_code == 404
    assert db.get(ProcesoAtencion, process_id).estado == EstadoProcesoAtencion.EN_ATENCION
    assert db.scalar(select(func.count()).select_from(OrdenPendiente)) == 0


def test_order_must_belong_to_the_patient_owner(operations):
    http, db, headers, *_ = operations
    process_id, actor = attention(operations)
    other = Usuario(nombre="Otro propietario", correo="other-billing@example.test", contrasena="hash", tipo=TipoUsuario.CLIENTE)
    db.add(other)
    db.flush()
    db.add(Cliente(usuario_id=other.id))
    db.commit()
    response = http.post("/operaciones/ordenes", headers=headers[actor], json=order_payload(db, process_id, client=other.id))
    assert response.status_code == 403, response.text
    assert db.scalar(select(func.count()).select_from(OrdenPendiente)) == 0


def test_attention_from_another_branch_cannot_be_selected_or_billed(operations):
    http, db, headers, *_ = operations
    process_id, _ = attention(operations)
    db.add(Sucursal(id=2, nombre="Otra sede"))
    db.commit()
    data = order_payload(db, process_id)
    other_branch = {**headers[4], "X-Sucursal-ID": "2"}
    response = http.get("/operaciones/atenciones", headers=other_branch, params={"cliente_id": 1})
    assert response.status_code == 200, response.text
    assert process_id not in {row["id"] for row in response.json()}
    response = http.post("/operaciones/ordenes", headers=other_branch, json=data)
    assert response.status_code == 403, response.text
    assert db.scalar(select(func.count()).select_from(OrdenPendiente)) == 0
