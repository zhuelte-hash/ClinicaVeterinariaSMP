# Revisión general del proyecto — 14/12/2026

> **Segunda actualización:** corregidos los puntos técnicos 4, 5 (rutas de archivos/
> respaldos identificadas) y 6. Suite backend: **835 aprobadas sin fallos ni omisiones**;
> frontend: 14 pruebas reproducibles, build correcto y 114 comprobaciones históricas
> aprobadas. [Detalle de pruebas y paginación](PRUEBAS_RENDIMIENTO_PAGINACION_2026-12-14.md).

> **Actualización posterior:** se prepararon en el índice de Git los archivos de la
> versión y se corrigieron los defectos 2 y 3. Verificación posterior: **804 pruebas
> aprobadas, cero fallos y cero omitidas**, con PostgreSQL temporal disponible.
> El diagnóstico y las cifras iniciales de abajo se conservan como antecedente.
> Detalle: [corrección de los tres primeros defectos](CORRECCIONES_TRES_DEFECTOS_2026-12-14.md).

## Conclusión

El proyecto tiene una base funcional y de validación importante: FastAPI, esquemas
Pydantic, servicios de negocio, restricciones SQL, permisos por rol/sede, migraciones,
pruebas HTTP y una configuración Docker dedicada a producción. Las comprobaciones
ejecutadas no detectaron fallos en las pruebas locales que pudieron completarse.

Todavía no debe darse por cerrado el despliegue definitivo. Hay defectos concretos,
brechas en las pruebas de interfaz y requisitos operativos que deben resolverse o
verificarse en un entorno previo a producción.

Alcance: revisión estática de configuración, autenticación, permisos, validaciones,
inventario, compras, adjuntos, automatizaciones y pruebas; ejecución local de suite,
compilación y auditorías. No representa una revisión exhaustiva de cada endpoint.
Se revisó el árbol de trabajo actual, que contiene modificaciones y archivos nuevos
todavía sin seguimiento en Git. No se modificó código funcional durante esta revisión.

## Comprobaciones ejecutadas

| Comprobación | Resultado actual |
| --- | --- |
| Backend: `python -m pytest -q -rs --tb=short --durations=10` | **757 aprobadas, 29 omitidas, 0 fallos**, 191,55 s |
| Frontend: `npm run build` | Correcto; tamaño inicial 632,41 kB, presupuesto de aviso 500 kB |
| Frontend: `npm audit --json` | 0 vulnerabilidades conocidas reportadas |
| Backend: `python -m pip_audit -r requirements-dev.txt --progress-spinner off` | Sin vulnerabilidades conocidas reportadas |
| Backend: `python -m pip check` | Dependencias compatibles |
| Frontend: `npm test` | **Falla:** `Cannot determine project or target for command` |
| Backend: `python -m alembic heads` | Una cabeza: `20261201_28` |
| Docker: `docker info` | Motor Docker no disponible |

Las pruebas se ejecutaron con `APP_ENV=test`, clave exclusiva de pruebas,
`DATABASE_URL=sqlite://` y costo de entrega de prueba, sin cargar el `.env` operativo.
Una primera ejecución excedió el límite de 240 segundos; la repetición completa
terminó correctamente con un límite mayor.

Las 29 omisiones corresponden a suites que exigen PostgreSQL aislado: ventas,
citas, pedidos, respaldo, concurrencia de cuentas, sedes e inventario/catálogo.
La cabeza de Alembic identifica la última revisión del código; no demuestra que
una base de datos concreta esté migrada a esa revisión.

No se reejecutaron recorridos de navegador ni el ensayo Docker de producción.
El README documenta 769 pruebas PostgreSQL aprobadas el 13/12/2026: es evidencia
histórica, distinta de las 786 instancias de prueba recogidas en esta revisión.

## Hallazgos priorizados

### 1. Alta — Cambios esenciales todavía no incorporados a Git

`git status --short` muestra sin seguimiento, entre otros:
`Dockerfile.production`, `compose.production.yaml`, `deploy/`, `.github/`,
`backend/app/passwords.py`, `backend/app/schemas/validation.py` y
`backend/app/services/file_validation_service.py`.

El código modificado ya importa algunos de esos módulos. Desplegar desde un clon
remoto sin incorporar el conjunto completo puede dejar sin configuración de
producción o producir errores de importación al iniciar.

**Acción:** revisar el diff y preparar una versión completa y reproducible con los
archivos necesarios; mantener fuera del repositorio las credenciales y datos locales.

### 2. Alta — Inventario depende de la fecha local del servidor

`backend/app/services/inventory_service.py:45,89,108` usa `date.today()` para
determinar lotes vendibles, rechazar recepciones vencidas y fechar egresos.
Las automatizaciones usan explícitamente `America/Lima`
(`backend/app/services/automation_service.py:49,80`). La imagen de producción no
establece la zona horaria de negocio.

En un servidor UTC, entre las 19:00 y las 23:59 de Perú la fecha puede ser la del
día siguiente: un lote que vence hoy puede dejar de venderse antes del cierre y
un egreso puede registrarse con otro día. Es un defecto visible en el código;
el escenario horario no fue reproducido con PostgreSQL en esta sesión.

**Acción:** centralizar la fecha de negocio en `America/Lima` y comprobar el límite
de medianoche UTC/Perú tanto en recepción como en venta y reportes.

### 3. Media — Validación incompleta del tipo de examen adjunto

`backend/app/routers/appointments.py:610` recibe `tipo_examen: str` sin longitud
ni normalización. La columna permite 100 caracteres
(`backend/app/models/clinic.py:661`).

Un texto demasiado largo puede llegar al guardado y provocar un error de base de
datos en PostgreSQL, en vez de una respuesta 422. Un valor vacío tampoco está
descartado expresamente. SQLite no aplica de la misma forma el límite de VARCHAR,
por lo que una suite local verde no basta para detectar esta diferencia.

**Acción:** definir longitud y contenido admitidos en la entrada y verificar que
el rechazo no deja cambios persistidos. El fallo PostgreSQL es previsto por lectura
de código y esquema, no reproducido en esta sesión.

### 4. Media — El comando de pruebas Angular no funciona

`frontend/package.json:9` declara `ng test`, pero `frontend/angular.json` únicamente
configura `build` y `serve`. No se encontraron archivos `*.spec.ts` en `frontend/src`.
`npm test` falló durante esta revisión.

Existen scripts de navegador en `backend/scripts/check_*_ui.py`; algunos usan API
controlada y otros integración con backend. Son evidencia útil, pero no equivalen
a una suite Angular ejecutable mediante el comando declarado. El workflow actual
compila y audita Angular, sin ejecutar esos recorridos de navegador. Playwright
tampoco figura en `backend/requirements-dev.txt`.

**Acción:** establecer un comando reproducible de pruebas de interfaz y ejecutar
los recorridos críticos en CI, documentando navegador y dependencias.

### 5. Media — Operaciones síncronas dentro de rutas asíncronas

Ejemplos: `backend/app/routers/purchases.py:37-43`,
`backend/app/routers/appointments.py:610-639` y
`backend/app/routers/reports.py:109-113` realizan consultas SQLAlchemy síncronas,
validación de imágenes/PDF o restauración después de leer el archivo.

`async def` no traslada automáticamente ese trabajo bloqueante a otro hilo.
`Dockerfile.production:24` inicia Uvicorn sin configurar varios workers. Bajo
carga, estas operaciones pueden retrasar otras peticiones. No se cuantificó
su impacto con una prueba de carga.

**Acción:** sacar trabajo bloqueante del bucle asíncrono y medir concurrencia,
latencia y memoria antes de dimensionar procesos/conexiones.

### 6. Media — Listados que crecerán con toda la información

Ejemplos: `AdminService.get_products()` y `get_stock_adjustments()` en
`backend/app/services/admin_service.py:52-56,187-197`, y
`InventoryService.receipts()` en `backend/app/services/inventory_service.py:117-119`.
No incorporan paginación. Otros módulos sí la tienen, como pedidos web.

**Acción:** paginar listados operativos y medir consultas con cantidades realistas.
Sin medición no se puede fijar un número fiable de usuarios simultáneos soportados.

### 7. Baja — Advertencias de compilación y compatibilidad

Angular excede el presupuesto inicial de aviso en 132,41 kB y muestra advertencias
CommonJS asociadas a generación de PDF. No impide compilar, pero puede aumentar la
carga inicial en móviles. Pytest emite una advertencia de deprecación del transporte
HTTPX del TestClient de Starlette; las pruebas siguen pasando.

**Acción:** reducir dependencias iniciales y planificar la actualización compatible
del transporte de pruebas, sin confundir estos avisos con fallos actuales.

## Estado de las comprobaciones del backend

Hay controles implementados en varias capas:

- **Cuentas:** correo normalizado y validado, nombres normalizados, teléfono de
  9–15 dígitos y contraseña de al menos ocho caracteres con límite UTF-8 de bcrypt.
- **Acceso:** JWT con caducidad, versión de sesión, cuenta activa/verificada,
  bloqueo tras cinco fallos de login, códigos/enlaces con caducidad y uso único.
- **Autorización:** dependencias de roles y permisos, comprobación de propiedad,
  sucursal activa y filtros ORM de sede en entidades operativas.
- **Dinero e inventario:** Decimal, límites de importes/cantidades, restricciones SQL,
  bloqueos de filas, claves de idempotencia y revalidación al aprobar ventas/pedidos.
- **Archivos:** límites de bytes, comprobación de contenido real, dimensiones,
  recodificación de fotografías públicas, rechazo de contenido activo en PDF y
  rutas de descarga privada para documentos sensibles.
- **Automatizaciones:** cola, reintentos y revalidación de vigencia/destinatario;
  en modo manual el envío requiere intervención humana.

Las pruebas contienen casos negativos HTTP y comprobaciones de persistencia, no
solo casos de éxito. No obstante, el número de casos incluye parametrizaciones y
no es un porcentaje de cobertura. No se encontró configuración de medición de
cobertura ni una suite de carga en los archivos revisados. El bloqueo por cuenta
no sustituye límites globales o por origen; no se identificó un limitador general
en la API/proxy revisados.

## Riesgos específicos al desplegar

1. **Base nueva y datos:** el compose productivo usa su propio PostgreSQL. No importa
   automáticamente los datos de la base local/Neon ni crea un administrador
   predeterminado. Debe prepararse el alta administrativa y el traslado de archivos,
   conservando rutas y permisos UID/GID 10001.
2. **Correo y cobros:** la plantilla de entorno deja SMTP y cuentas de cobro vacíos.
   Sin SMTP el registro/recuperación puede responder 503; sin configuración de Yape/
   Plin el método correspondiente queda deshabilitado. Comprobar recepción real.
3. **Copias automáticas opcionales:** `compose.production.yaml:82-148` coloca el
   respaldo/restauración bajo el perfil `backups`. El arranque básico documentado
   no lo activa. Configurar repositorio externo, inicialización, contraseña,
   retención y recuperación de prueba. Un volumen local no cubre pérdida del servidor.
4. **Supervisión:** hay healthchecks y heartbeat, pero `unhealthy` por sí solo no
   reinicia un contenedor. Un worker vivo que falla repetidamente necesita alertas
   e intervención/recuperación definida. No se identificó alertado externo en la
   configuración revisada.
5. **Dominio y migraciones:** falta comprobar DNS/HTTPS definitivo, migración de una
   copia representativa de datos y retorno a una versión anterior. El ensayo local
   documentado no acredita estos aspectos del servidor real.

## Orden recomendado

1. Completar y revisar la versión de Git que se va a desplegar.
2. Corregir fecha de negocio y validación del adjunto; añadir regresiones dirigidas.
3. Activar Docker y ejecutar `backend/scripts/test_postgres.py --all` y
   `backend/scripts/check_production.py --backups` con entornos aislados.
4. Resolver el comando de pruebas frontend e integrar recorridos críticos en CI.
5. Ensayar instalación/migración de datos, correo real, cobro, copias externas y
   restauración en un entorno previo a producción.
6. Medir carga y después ajustar paginación, trabajo bloqueante y recursos.

**Balance:** buen avance funcional y de validación; sin fallos en las pruebas
locales ejecutadas. El cierre de preparación para producción sigue condicionado
a PostgreSQL/Docker actuales, correcciones concretas y ensayo del entorno definitivo.
