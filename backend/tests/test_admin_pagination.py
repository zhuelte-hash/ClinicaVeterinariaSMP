"""Paginación HTTP: límites, búsqueda global, totales y aislamiento por sede."""
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models.clinic import AjusteInventario, Producto
from app.models.operations import CompraProveedor, Sucursal
from app.models.user import Usuario
from test_admin_clinical_flows import clinic
from test_priority_stories import operations


@pytest.fixture
def paged_inventory(operations):
    http, db, headers, _, product_id = operations
    db.add(Sucursal(id=2, nombre="Segunda sede")); db.flush()
    products = [Producto(nombre=f"Producto {i:03}", sku=f"PAG-{i:03}", categoria_id=1,
                         precio_venta=10, stock_actual=2, stock_minimo=3, sucursal_id=1)
                for i in range(55)]
    products.append(Producto(nombre="Otra sede", sku="OTRA-SEDE", categoria_id=1,
                             precio_venta=10, stock_actual=1000, sucursal_id=2))
    products.append(Producto(nombre="Inactivo", sku="INACTIVO", categoria_id=1,
                             precio_venta=10, stock_actual=0, activo=False, sucursal_id=1))
    db.add_all(products); db.flush()
    for i in range(55):
        db.add(AjusteInventario(producto_id=product_id, usuario_id=4,
                               cantidad_anterior=1, cantidad_nueva=2, motivo=f"Ajuste {i:03}"))
        db.add(CompraProveedor(proveedor_id=1, usuario_id=4, sucursal_id=1,
                               documento=f"PAG-{i:03}", total=Decimal("10.00"), detalles=[]))
    db.add(CompraProveedor(proveedor_id=1, usuario_id=4, sucursal_id=2,
                           documento="COMPRA-OTRA-SEDE", total=10, detalles=[]))
    db.add(AjusteInventario(producto_id=products[-2].id, usuario_id=4,
                           cantidad_anterior=1, cantidad_nueva=2, motivo="Otra sede"))
    db.commit()
    return http, db, headers, product_id


@pytest.mark.parametrize("prefix", ["", "/api"])
@pytest.mark.parametrize("path,total", [("/admin/productos", 56), ("/admin/inventario", 56),
                                         ("/admin/ajustes-inventario", 55), ("/admin/operaciones/compras", 55)])
def test_bounded_pages_and_branch_scoped_totals(paged_inventory, prefix, path, total):
    http, _, headers, _ = paged_inventory
    default = http.get(prefix + path, headers=headers[4])
    assert default.status_code == 200, default.text
    assert len(default.json()) == 50
    assert default.headers["x-total-count"] == str(total)
    first = http.get(prefix + path, headers=headers[4], params={"pagina": 1, "tamano_pagina": 10})
    second = http.get(prefix + path, headers=headers[4], params={"pagina": 2, "tamano_pagina": 10})
    repeated = http.get(prefix + path, headers=headers[4], params={"pagina": 2, "tamano_pagina": 10})
    assert second.status_code == 200 and second.json() == repeated.json()
    assert len(first.json()) == len(second.json()) == 10
    assert not {row["id"] for row in first.json()} & {row["id"] for row in second.json()}
    assert second.headers["x-page"] == "2" and second.headers["x-page-size"] == "10"
    empty = http.get(prefix + path, headers=headers[4], params={"pagina": 999})
    assert empty.json() == [] and empty.headers["x-total-count"] == str(total)
    denied = http.get(prefix + path, headers=headers[1])
    assert denied.status_code == 403


@pytest.mark.parametrize("path", ["/admin/productos", "/admin/inventario", "/admin/ajustes-inventario", "/admin/operaciones/compras"])
@pytest.mark.parametrize("params", [{"pagina": 0}, {"tamano_pagina": 0}, {"tamano_pagina": 101}, {"pagina": 1_000_001}])
def test_invalid_pagination_rejected(operations, path, params):
    http, _, headers, *_ = operations
    assert http.get(path, headers=headers[4], params=params).status_code == 422


def test_search_filters_and_summary_are_not_limited_to_first_page(paged_inventory):
    http, _, headers, _ = paged_inventory
    response = http.get("/admin/productos", headers=headers[4], params={"q": "PAG-054"})
    assert response.status_code == 200, response.text
    assert [row["sku"] for row in response.json()] == ["PAG-054"]
    assert response.headers["x-total-count"] == "1"
    low = http.get("/admin/inventario", headers=headers[4], params={"solo_bajo_stock": True, "tamano_pagina": 10})
    assert low.headers["x-total-count"] == "55" and len(low.json()) == 10
    summary = http.get("/admin/inventario/resumen", headers=headers[4])
    assert summary.status_code == 200, summary.text
    assert summary.json()["total"] == 56 and summary.json()["bajo_stock"] == 55
    assert len(summary.json()["productos_bajo_stock"]) == 5
    assert len(summary.json()["mayor_stock"]) == 3
    assert summary.json()["unidades"] == [{"unidad": "unidad", "cantidad": 120}]
    included = http.get("/admin/productos", headers=headers[4], params={"include_inactive": True})
    assert included.headers["x-total-count"] == "57"


def test_inventory_export_remains_complete(paged_inventory):
    from io import BytesIO
    from zipfile import ZipFile
    from xml.etree import ElementTree
    http, _, headers, _ = paged_inventory
    exported = http.get("/admin/operaciones/exportar/inventario", headers=headers[4],
                        params={"desde": "2026-12-01", "hasta": "2026-12-31"})
    assert exported.status_code == 200, exported.text
    with ZipFile(BytesIO(exported.content)) as archive:
        sheet = ElementTree.fromstring(archive.read("xl/worksheets/sheet1.xml"))
    assert len(sheet.findall(".//{*}sheetData/{*}row")) == 57  # Cabecera + 56 productos activos.
