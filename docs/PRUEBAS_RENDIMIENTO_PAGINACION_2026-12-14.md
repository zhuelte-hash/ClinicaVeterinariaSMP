# Pruebas frontend, trabajo bloqueante y paginación — 14/12/2026

## Resultado

Se implementaron los tres puntos técnicos priorizados: pruebas de navegador
reproducibles, ejecución fuera del bucle asíncrono para archivos/respaldos y
paginación de los listados administrativos identificados en la revisión.

| Comprobación | Resultado |
| --- | --- |
| Suite completa, `backend/scripts/test_postgres.py --all` | **835 aprobadas, 0 omitidas, 0 fallos**, 302,31 s |
| `npm test` desde frontend | **14 aprobadas**, 36,8 s; escritorio y móvil |
| `npm run build` | Correcto; tamaño inicial 632,41 kB |
| `npm audit --json` | 0 vulnerabilidades conocidas reportadas |
| `check_five_stories_ui.py` | 12 comprobaciones aprobadas |
| `check_four_stories_ui.py` | 12 comprobaciones aprobadas |
| `check_independent_stories_ui.py` | 26 comprobaciones aprobadas |
| `check_fundamental_stories_ui.py` | 64 comprobaciones aprobadas |

La suite backend incluye integraciones nativas PostgreSQL y suites HTTP con SQLite
aislado: el total no significa 835 pruebas nativas PostgreSQL. La instancia temporal
se migró a `20261201_28`; su contenedor y red se retiraron al terminar.

Las pruebas de navegador usan la aplicación Angular real y respuestas de API
controladas. Son distintas de las pruebas HTTP/JWT y de persistencia del backend.

## 1. Pruebas reproducibles del frontend

`npm test` ejecuta ahora Playwright, con Chromium headless y dos perfiles de pantalla:
escritorio y móvil. Se fijó la versión del ejecutor y se actualizó el lockfile.
Cada ejecución inicia y cierra su propio servidor Angular en el puerto local 4201.
No requiere un backend operativo ni credenciales reales.

Los siete escenarios se ejecutan en ambos perfiles:

- Formulario de login: rechazo de entradas incompletas antes del envío.
- Mensaje y recuperación del formulario tras HTTP 401.
- Mensaje y recuperación del formulario tras HTTP 423.
- Acceso anónimo al panel: exige el diálogo de autenticación sin mostrar el panel.
- Productos: página siguiente y búsqueda de un producto fuera de la página inicial.
- Inventario y ajustes: navegación independiente y totales globales.
- Recepciones: navegación del historial y conservación de artículos seleccionados
  al buscar/cambiar la página de productos.

El workflow `.github/workflows/checks.yml` instala Chromium y ejecuta estas pruebas
después de compilar. Esta revisión verifica la ejecución local; el resultado de
GitHub Actions se obtendrá al publicar la versión.

Comandos desde `frontend`, con Node compatible:

```powershell
npm ci
npx playwright install chromium --only-shell
npm test
```

En Linux/CI se usa `npx playwright install --with-deps chromium --only-shell`.
`npm run test:headed` requiere instalar también el navegador completo con
`npx playwright install chromium`.

Los archivos del ejecutor y sus pruebas se excluyen de la compilación de la
aplicación mediante `tsconfig.json`. Los resultados y trazas locales están ignorados
en Git. Esta suite es de navegador; no se presenta como cobertura unitaria Angular.

También se actualizaron los dobles de API de cuatro recorridos históricos para
los nuevos resúmenes; se corrigieron sus dependencias desactualizadas de contacto,
apertura de opciones del formulario y tratamiento de telemetría externa del mapa.

## 2. Trabajo bloqueante fuera del bucle asíncrono

Se convirtieron a rutas síncronas `def`, ejecutadas por el thread pool de FastAPI:

- Subida de fotografías de productos.
- Subida de fotografías de mascotas.
- Subida de adjuntos clínicos.
- Subida de fotografías de instalaciones.
- Creación de pedidos web con comprobante.
- Adjuntar comprobantes a órdenes.
- Verificación de restauración de respaldo.

El nuevo `read_upload_sync` lee como máximo el límite más un byte y cierra el archivo
incluso si la lectura falla. Se conservan validación por contenido, permisos,
transacciones y límites de tamaño. La lectura asíncrona existente se conserva.

Se añadieron cinco casos backend: lectura/cierre en los límites y dos escenarios
con trabajo pesado controlado (imagen y restauración). Comprueban que ese trabajo
se ejecuta en otro hilo y que `/health` responde antes de liberar el procesamiento.
Esto comprueba aislamiento del bucle HTTP, no capacidad bajo carga ni tiempos
máximos de procesamiento de documentos reales.

## 3. Listados paginados y búsqueda

Endpoints de listado afectados, tanto directos como bajo `/api`:

- `GET /admin/productos`
- `GET /admin/inventario`
- `GET /admin/ajustes-inventario`
- `GET /admin/operaciones/compras`

Conservan el cuerpo como array. Ahora están acotados por defecto: los consumidores
que necesiten más resultados deben solicitar páginas, no asumir un catálogo entero.

| Parámetro | Regla |
| --- | --- |
| `pagina` | Predeterminado 1; entre 1 y 1.000.000 |
| `tamano_pagina` | Predeterminado 50; entre 1 y 100 |
| `q` (productos/inventario) | Búsqueda en servidor, máximo 200 caracteres |
| `categoria_id` (productos) | Identificador positivo |
| `sin_foto` (productos) | Filtra fotografías sin asignar/imagen de reserva |
| `solo_bajo_stock` (inventario) | Existencia menor o igual al mínimo |

Las respuestas incluyen `X-Total-Count`, `X-Page` y `X-Page-Size`, expuestas mediante
CORS. El total corresponde a los filtros y a la sede autorizada. El orden incorpora
el ID para hacer determinista la navegación cuando hay nombres iguales.

La interfaz solicita 20 registros por página y muestra controles Anterior/Siguiente.
La búsqueda consulta el conjunto completo antes de paginar; las respuestas antiguas
de una búsqueda no reemplazan resultados de una solicitud más reciente.

Los endpoints `/admin/productos/resumen` y `/admin/inventario/resumen` calculan
totales de sede y existencias por unidad mediante agregaciones SQL. Las listas
destacadas del dashboard están acotadas (cinco productos con bajo stock y tres
con mayor stock). Los contadores globales no se calculan desde una página parcial.

Kardex conserva el producto elegido al navegar por inventario. Recepciones conserva
los artículos elegidos al buscar/navegar por el selector. La exportación Excel de
inventario mantiene el conjunto completo; no queda recortada a la primera página.

Se añadieron 26 casos HTTP/JWT: límites, totales, páginas sin duplicados, búsqueda
fuera de la primera página, permisos, aislamiento por sede, resumen y exportación
completa. Se verifican igualmente los prefijos directos y `/api`.

## Publicación y alcance

Los cambios no necesitan una migración nueva. Frontend y backend deben publicarse
juntos por los parámetros/metadatos nuevos de paginación.

Siguen pendientes el dimensionamiento mediante pruebas de carga, las advertencias
de tamaño/CommonJS y la deprecación de HTTPX/TestClient. El ensayo HTTPS de producción,
las copias externas y los proveedores del servidor definitivo no forman parte de
esta ejecución. No se creó un commit ni se publicó al remoto.
