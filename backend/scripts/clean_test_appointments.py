"""Limpia exclusivamente las citas de prueba revisadas, con respaldo privado previo.

Sin --apply solo muestra el plan. No elimina ventas ni movimientos de inventario.
"""
import argparse
import base64
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

from sqlalchemy import MetaData, and_, delete, func, or_, select, text

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
from app.database import SCHEMA, engine


REVIEWED_IDS = {3, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 39, 40}
PROTECTED = {
    'usuarios', 'clientes', 'mascotas', 'productos', 'cajas', 'ordenes_cobro',
    'detalles_orden_cobro', 'abonos_orden', 'movimientos_caja',
    'movimientos_inventario', 'lotes_inventario', 'pedidos_web',
    'detalle_pedido_web', 'comprobantes_venta', 'egresos',
}


def encode(value):
    if isinstance(value, bytes):
        return {'base64': base64.b64encode(value).decode('ascii')}
    return str(value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    engine.echo = False
    metadata = MetaData(schema=SCHEMA)
    metadata.reflect(bind=engine)
    appointments = metadata.tables[f'{SCHEMA}.citas']
    incoming = {}
    for table in metadata.tables.values():
        for constraint in table.foreign_key_constraints:
            parent = next(iter(constraint.elements)).column.table
            incoming.setdefault(parent.fullname, []).append((table, constraint))

    with engine.connect() as connection, connection.begin():
        connection.execute(text("SET LOCAL lock_timeout = '10s'"))
        connection.execute(text("SET LOCAL statement_timeout = '30s'"))
        if not args.apply:
            connection.execute(text('SET TRANSACTION READ ONLY'))
        # Keep the complete deletion set stable while backing it up and deleting.
        else:
            connection.execute(text('LOCK TABLE ' + ', '.join(
                connection.dialect.identifier_preparer.format_table(table)
                for table in metadata.tables.values()
            ) + ' IN SHARE ROW EXCLUSIVE MODE'))
        roots = connection.execute(select(appointments).where(
            appointments.c.id.in_(REVIEWED_IDS)
        ).order_by(appointments.c.id)).mappings().all()
        for row in roots:
            reason = (row['motivo'] or '').strip().lower()
            if row['id'] == 3:
                valid = reason == 'hhhhh'
            else:
                valid = 'prueba' in reason or reason.startswith('n9-20261128')
            if not valid:
                raise RuntimeError(f"La cita {row['id']} cambió: se cancela la limpieza.")

        records = {}
        deletion_order = []
        visited = set()

        def visit(table, row):
            keys = list(table.primary_key.columns)
            if not keys:
                raise RuntimeError(f'Tabla sin clave primaria: {table.name}')
            identity = (table.fullname, tuple(row[key.name] for key in keys))
            if identity in visited:
                return
            if table.name in PROTECTED:
                raise RuntimeError(f'Hay datos financieros o compartidos relacionados en {table.name}; se cancela la limpieza.')
            visited.add(identity)
            records.setdefault(table.name, []).append(dict(row))
            for child, constraint in incoming.get(table.fullname, []):
                predicate = and_(*[
                    element.parent == row[element.column.name]
                    for element in constraint.elements
                ])
                for child_row in connection.execute(select(child).where(predicate)).mappings():
                    visit(child, child_row)
            deletion_order.append((table, and_(*[key == row[key.name] for key in keys])))

        for row in roots:
            visit(appointments, row)
        # Message entity IDs are polymorphic rather than foreign keys: match
        # their event/key namespace as well as the corresponding entity ID.
        messages = metadata.tables[f'{SCHEMA}.mensajes_salida']
        message_conditions = []
        for row in roots:
            message_conditions.extend(messages.c.clave.startswith(prefix)
                                      for prefix in (f"cita:{row['id']}:", f"vet:{row['id']}:",
                                                     f"recordatorio_24h:{row['id']}:", f"recordatorio_2h:{row['id']}:"))
        for table_name, events in {
            'procesos_atencion': {'receta', 'laboratorio', 'encuesta'},
            'aplicaciones_preventivas': {'vacuna'},
            'ordenes_pendientes': {'orden_creada', 'orden_recordatorio'},
        }.items():
            ids = [row['id'] for row in records.get(table_name, [])]
            if ids:
                message_conditions.append(and_(messages.c.evento.in_(events), messages.c.entidad_id.in_(ids)))
        if message_conditions:
            for row in connection.execute(select(messages).where(or_(*message_conditions))).mappings():
                visit(messages, row)
        protected_counts = {
            name: connection.scalar(select(func.count()).select_from(metadata.tables[f'{SCHEMA}.{name}']))
            for name in PROTECTED if f'{SCHEMA}.{name}' in metadata.tables
        }
        summary = {name: len(rows) for name, rows in sorted(records.items())}
        print(json.dumps({'aplicar': args.apply, 'citas': [row['id'] for row in roots],
                          'registros_relacionados': summary}, ensure_ascii=True))
        if not args.apply or not roots:
            return
        backup_dir = BACKEND / 'clinical_private'
        if not backup_dir.is_dir():
            raise RuntimeError('No existe el directorio privado de respaldo.')
        backup = backup_dir / ('limpieza_citas_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
        payload = {
            'fecha_utc': datetime.now(timezone.utc).isoformat(), 'schema': SCHEMA,
            'motivo': 'Limpieza de pruebas confirmada por el usuario',
            'registros': records,
            'orden_eliminacion': [table.name for table, _ in deletion_order],
        }
        with backup.open('x', encoding='utf-8') as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2, default=encode)
            stream.flush()
            import os
            os.fsync(stream.fileno())
        for table, predicate in deletion_order:
            result = connection.execute(delete(table).where(predicate))
            if result.rowcount != 1:
                raise RuntimeError(f'Conteo inesperado en {table.name}; se revierte la limpieza.')
        remaining = connection.execute(select(appointments.c.id).where(
            appointments.c.id.in_(REVIEWED_IDS)
        )).scalars().all()
        if remaining:
            raise RuntimeError('Quedan citas seleccionadas; se revierte la limpieza.')
        for name, count in protected_counts.items():
            current = connection.scalar(select(func.count()).select_from(metadata.tables[f'{SCHEMA}.{name}']))
            if current != count:
                raise RuntimeError(f'Se alteraron datos compartidos de {name}; se revierte la limpieza.')
        print(f'Respaldo: {backup}')
    print('Limpieza confirmada y transacción completada.')


if __name__ == '__main__':
    try:
        main()
    finally:
        engine.dispose()
