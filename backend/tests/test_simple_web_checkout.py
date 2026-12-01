"""Compra web por número de Yape y boleta simple, con HTTP/JWT y BD aislada."""
import json
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from test_admin_clinical_flows import clinic
from test_priority_stories import operations, proof
from app.config import get_settings
from app.models.clinic import Producto
from app.models.purchase import PedidoWeb


def configure_yape(monkeypatch):
    settings = get_settings()
    for field, value in {"purchase_yape_phone": "995537421", "purchase_yape_holder": "", "purchase_yape_qr_url": "", "purchase_plin_phone": ""}.items():
        monkeypatch.setattr(settings, field, value)


def payload(product):
    return {"clave_idempotencia": str(uuid4()), "cliente": {"nombreCompleto": "María Pérez", "celular": "999888777", "tipoEntrega": "Recojo en clínica", "tipoComprobante": "Boleta", "dni": "12345678"}, "items": [{"producto_id": product, "cantidad": 1}], "metodo_pago": "yape", "numero_operacion": "12345678", "total_esperado": "20.00"}


def submit(http, headers, data):
    return http.post("/pedidos-web", headers=headers, data={"datos": json.dumps(data)}, files={"comprobante": ("pago.png", proof(), "image/png")})


def test_yape_phone_only_purchase_waits_for_review_and_generates_receipt(operations, monkeypatch):
    http, db, headers, _, product = operations
    configure_yape(monkeypatch)
    config = http.get("/pedidos-web/configuracion").json()["payment"]
    assert config["Yape"]["enabled"] and config["Yape"]["phone"] == "995537421"
    assert not config["Yape"]["holder"] and not config["Yape"]["qrUrl"]
    assert not config["Plin"]["enabled"]
    data = payload(product)
    response = submit(http, headers[1], data)
    assert response.status_code == 201, response.text
    saved = response.json()
    assert saved["datos_cliente"]["tipoComprobante"] == "Boleta"
    assert saved["datos_cliente"]["ruc"] == saved["datos_cliente"]["razonSocial"] == ""
    assert saved["estado_pago"] == "PAGO_ENVIADO" and saved["venta_id"] is None
    assert submit(http, headers[1], data).json()["id"] == saved["id"]
    assert db.get(Producto, product).stock_actual == 10
    reviewed = http.post(f"/pedidos-web/{saved['id']}/revision", headers=headers[5], json={"accion": "APROBAR"})
    assert reviewed.status_code == 200, reviewed.text
    assert db.get(Producto, product).stock_actual == 9
    receipt = http.get(f"/operaciones/ventas/{reviewed.json()['venta_id']}/boleta", headers=headers[1])
    assert receipt.status_code == 200 and receipt.content.startswith(b"%PDF-")


@pytest.mark.parametrize("customer", [
    {"tipoComprobante": "Factura", "dni": "", "ruc": "20123456789", "razonSocial": "Empresa de prueba"},
    {"ruc": "20123456789"},
    {"razonSocial": "Empresa de prueba"},
    {"dni": ""},
    {"dni": "1234567"},
])
def test_new_orders_require_simple_boleta_customer_data(operations, monkeypatch, customer):
    http, db, headers, _, product = operations
    configure_yape(monkeypatch)
    data = payload(product)
    data["cliente"].update(customer)
    assert submit(http, headers[1], data).status_code == 422
    assert db.scalar(select(func.count()).select_from(PedidoWeb)) == 0


def test_historical_invoice_orders_remain_readable(operations, monkeypatch):
    http, db, headers, _, product = operations
    configure_yape(monkeypatch)
    response = submit(http, headers[1], payload(product))
    assert response.status_code == 201, response.text
    saved = db.get(PedidoWeb, response.json()["id"])
    saved.datos_cliente = {**saved.datos_cliente, "tipoComprobante": "Factura", "dni": "", "ruc": "20123456789", "razonSocial": "Empresa histórica"}
    db.commit()
    response = http.get(f"/pedidos-web/{saved.id}", headers=headers[1])
    assert response.status_code == 200, response.text
    assert response.json()["datos_cliente"]["razonSocial"] == "Empresa histórica"


def test_phone_is_required_to_offer_wallet_payment(operations, monkeypatch):
    http, _, headers, _, product = operations
    configure_yape(monkeypatch)
    settings = get_settings()
    monkeypatch.setattr(settings, "purchase_yape_phone", "   ")
    monkeypatch.setattr(settings, "purchase_yape_holder", "Clínica")
    monkeypatch.setattr(settings, "purchase_yape_qr_url", "/qr.png")
    assert not http.get("/pedidos-web/configuracion").json()["payment"]["Yape"]["enabled"]
    assert submit(http, headers[1], payload(product)).status_code == 409
