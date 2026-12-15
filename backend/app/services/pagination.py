"""Paginación acotada manteniendo las respuestas de listado como arrays."""
from fastapi import Query
from sqlalchemy import func, select


class Pagination:
    def __init__(self, pagina: int = Query(1, ge=1, le=1_000_000),
                 tamano_pagina: int = Query(50, ge=1, le=100)):
        self.page = pagina
        self.size = tamano_pagina


def select_page(db, statement, pagination, response):
    total = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery()))
    response.headers["X-Total-Count"] = str(total)
    response.headers["X-Page"] = str(pagination.page)
    response.headers["X-Page-Size"] = str(pagination.size)
    return db.execute(statement.offset((pagination.page - 1) * pagination.size).limit(pagination.size))
