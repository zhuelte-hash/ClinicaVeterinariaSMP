# Corrección de los tres primeros defectos — 14/12/2026

## 1. Preparación de la versión en Git

Se revisaron los cambios de validaciones y despliegue y se añadieron explícitamente
al índice los archivos necesarios: módulos nuevos, configuración Docker productiva,
proxy, respaldos, comprobaciones automáticas, dependencias, pruebas y documentación.
Se conservan las modificaciones previas del árbol de trabajo.

Se añadió `desktop.ini` a `.gitignore`. Se comprobó que `.env`, `.env.production`,
archivos de pacientes, subidas, dependencias y compilados no están incluidos entre
los cambios preparados. Las plantillas de entorno sí están incluidas.

**Estado:** preparación local completa. El commit y la publicación remota siguen
pendientes; los archivos preparados en el índice aún no aparecen en un clon remoto.
No se ha creado un commit ni publicado cambios durante esta corrección.

## 2. Fecha de negocio de inventario

- Nuevo módulo `backend/app/services/business_time.py`: reloj UTC y fecha explícita
  de negocio en `America/Lima`, independiente de la zona del sistema operativo.
- `policy_service.py` conserva su exportación `ZONE` usando la misma definición.
- `inventory_service.py` aplica la fecha de Perú al consumo de lotes, validación de
  vencimiento en recepción y fecha del egreso de mercadería.
- Una recepción calcula su fecha una sola vez, evitando diferentes días entre
  líneas y egreso si atraviesa medianoche durante su procesamiento.

Pruebas HTTP/JWT en `backend/tests/test_inventory_business_date.py`:

1. A las 00:00 UTC continúa el día anterior en Perú.
2. A las 04:59:59 UTC el lote que vence ese día peruano sigue disponible.
3. A las 05:00 UTC comienza el nuevo día peruano.
4. Un lote vencido al llegar la medianoche peruana no puede venderse ni recibirse;
   el rechazo no altera existencias ni crea compras, lotes o egresos.

También se comprueba que el egreso aparece en el reporte del día correcto y que el
estado mostrado por lotes concuerda con la disponibilidad de venta.

## 3. Tipo de examen adjunto

- Se añadió `ClinicalExamType` en `backend/app/schemas/appointments.py`.
- El parámetro de consulta conserva su nombre y contrato: `tipo_examen`.
- Se recortan espacios al principio/final y se exigen entre 1 y 100 caracteres
  después de recortar, de acuerdo con el límite de la columna existente.
- Vacíos, solo espacios y longitudes excesivas producen HTTP 422 antes de escribir
  archivos o guardar ficha/adjunto/aviso.
- No se requiere una migración ni modificar registros existentes.

Se añadieron 14 casos a `backend/tests/test_file_validation.py` para las rutas
directas y `/api`: entradas inválidas, ausencia de efectos persistidos,
normalización y aceptación del límite exacto de 100 caracteres.

## Verificación ejecutada

| Comprobación | Resultado |
| --- | --- |
| Regresiones de fecha de inventario | 4 aprobadas |
| Suite de validación de archivos, incluidos casos nuevos | 37 aprobadas |
| Suite local sin PostgreSQL explícito | 775 aprobadas, 29 omitidas, 0 fallos; 219,81 s |
| `backend/scripts/test_postgres.py --all` | **804 aprobadas, 0 omitidas, 0 fallos; 313,41 s** |

Docker estuvo disponible durante la comprobación final. El ejecutor creó una base
PostgreSQL 15 temporal, aplicó las migraciones hasta `20261201_28` y ejecutó todas
las suites, incluidas las 29 integraciones nativas antes omitidas. Las suites HTTP
que usan SQLite aislado siguen usando SQLite: el total no significa 804 pruebas
nativas PostgreSQL. El contenedor y la red de pruebas se retiraron al finalizar.

Se mantiene una advertencia de deprecación del transporte HTTPX de TestClient,
sin fallos asociados. Estas correcciones no reejecutan el ensayo HTTPS Docker ni
los recorridos de navegador; sus requisitos y hallazgos restantes continúan en
el informe general.
