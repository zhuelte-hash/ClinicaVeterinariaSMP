from decimal import Decimal

from pydantic import BaseModel


class PublicCatalogOrigin(BaseModel):
    especie: str | None = None
    tipo_precio_venta: str | None = None
    fecha_consulta: str | None = None


class PublicProductRead(BaseModel):
    id: int
    sku: str
    nombre: str
    precio_venta: Decimal | None
    stock_actual: float
    activo: bool
    imagen_url: str
    categoria_id: int
    categoria_nombre: str
    marca: str | None
    presentacion: str | None
    subcategoria: str | None
    catalogo_origen: PublicCatalogOrigin | None
    es_demostracion: bool
    descripcion: str | None
    especies: list[str]
    unidad_medida: str
    fraccionable: bool
