"""Vencimientos y egresos en los límites UTC/Perú, mediante HTTP y JWT reales."""
import datetime as dt

import pytest
from sqlalchemy import func, select

from app.models.clinic import Producto
from app.models.operations import CompraProveedor, Egreso, LoteInventario
from app.services import access_service, business_time
from test_admin_clinical_flows import clinic
from test_priority_stories import operations


@pytest.mark.parametrize("instant,expected_date", [
    ("2026-12-15T00:00:00+00:00", "2026-12-14"),
    ("2026-12-15T04:59:59+00:00", "2026-12-14"),
    ("2026-12-15T05:00:00+00:00", "2026-12-15"),
])
def test_receipt_expense_report_and_sale_use_peru_day(operations, monkeypatch, instant, expected_date):
    http, db, headers, _, product_id = operations
    current = dt.datetime.fromisoformat(instant)
    monkeypatch.setattr(business_time, "now", lambda: current)
    monkeypatch.setattr(access_service, "now", lambda: current)
    product = db.get(Producto, product_id)
    # Aislar la disponibilidad en el lote recibido, sin saldo inicial vendible.
    product.stock_actual = 0
    product.requiere_vencimiento = True
    for lot in db.scalars(select(LoteInventario).where(LoteInventario.producto_id == product_id)):
        lot.cantidad = 0
    db.commit()
    received = http.post("/admin/operaciones/compras", headers=headers[4], json={
        "proveedor_id": 1, "documento": "FECHA-PERU-1",
        "detalles": [{"producto_id": product_id, "cantidad": 2, "costo_unitario": "5.00",
                      "lote": "VENCE-HOY", "vencimiento": expected_date}],
    })
    assert received.status_code == 201, received.text
    purchase_id = received.json()["id"]
    expense = db.scalar(select(Egreso).where(Egreso.compra_id == purchase_id))
    assert expense.fecha.isoformat() == expected_date
    expenses = http.get("/admin/operaciones/egresos", headers=headers[4],
                        params={"desde": expected_date, "hasta": expected_date})
    assert expenses.status_code == 200, expenses.text
    assert expense.id in {row["id"] for row in expenses.json()}
    lots = http.get("/admin/operaciones/lotes", headers=headers[4], params={"producto_id": product_id})
    assert lots.status_code == 200, lots.text
    assert next(row for row in lots.json() if row["codigo"] == "VENCE-HOY")["estado_vencimiento"] == "por_vencer"
    sold = http.post("/api/ventas", headers=headers[5], json={
        "cliente_id": 1, "medio_pago": "efectivo", "items": [{"producto_id": product_id, "cantidad": 1}],
    })
    assert sold.status_code == 201, sold.text
    assert db.get(Producto, product_id).stock_actual == 1


def test_lot_expires_at_peru_midnight_and_rejected_receipt_has_no_effect(operations, monkeypatch):
    http, db, headers, _, product_id = operations
    monkeypatch.setattr(business_time, "now", lambda: dt.datetime(2026, 12, 15, 5, tzinfo=dt.timezone.utc))
    product = db.get(Producto, product_id)
    product.requiere_vencimiento = True
    for lot in db.scalars(select(LoteInventario).where(LoteInventario.producto_id == product_id)):
        lot.vencimiento = dt.date(2026, 12, 14)
    db.commit()
    stock = product.stock_actual
    rejected_sale = http.post("/api/ventas", headers=headers[5], json={
        "cliente_id": 1, "medio_pago": "efectivo", "items": [{"producto_id": product_id, "cantidad": 1}],
    })
    assert rejected_sale.status_code == 409, rejected_sale.text
    counts = {model: db.scalar(select(func.count()).select_from(model))
              for model in (CompraProveedor, Egreso, LoteInventario)}
    rejected_receipt = http.post("/admin/operaciones/compras", headers=headers[4], json={
        "proveedor_id": 1, "documento": "VENCIDO-PERU-1",
        "detalles": [{"producto_id": product_id, "cantidad": 1, "costo_unitario": "5.00",
                      "lote": "AYER", "vencimiento": "2026-12-14"}],
    })
    assert rejected_receipt.status_code == 422, rejected_receipt.text
    assert db.get(Producto, product_id).stock_actual == stock
    for model, count in counts.items():
        assert db.scalar(select(func.count()).select_from(model)) == count
