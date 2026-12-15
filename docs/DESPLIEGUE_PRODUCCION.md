# Despliegue de producción

## Arquitectura preparada

`compose.production.yaml` usa PostgreSQL 15 propio y estos servicios:

- **database:** datos persistentes; sin puerto publicado al exterior.
- **migrate:** aplica `alembic upgrade head` antes del arranque de la API.
- **backend:** Uvicorn sin recarga, con Angular compilado dentro de la imagen;
  se ejecuta con UID 10001, sin root.
- **worker:** proceso independiente para automatizaciones y reintentos, con
  reinicio si termina y comprobación de ciclos completados.
- **proxy:** Caddy, redirección HTTP → HTTPS, renovación de certificados,
  compresión y límite de 55 MB para la petición completa.

La aplicación comparte dominio: interfaz en `/`, API en `/api`. Solo el proxy
publica los puertos 80 y 443. Las cabeceras de proxy se aceptan en la red Docker
interna; el puerto 8000 de la API no se publica en este compose.

`Dockerfile.production` compila el frontend en una etapa Node separada y copia
solo sus archivos finales a la imagen Python. El contexto excluye `.env`, claves,
archivos clínicos, subidas locales y dependencias del equipo. La compilación
Angular ya no descarga Google Fonts para incrustarlas en HTML: las fuentes siguen
declarándose en la página y el navegador puede solicitarlas con sus alternativas
tipográficas habituales.

## Configurar el servidor

Requisitos: Docker con Compose v2, dominio apuntando al servidor y acceso entrante
a TCP 80/443. Si publicas un registro AAAA, debe apuntar también al servidor correcto.

Desde la raíz del proyecto:

```powershell
Copy-Item .env.production.example .env.production
python -c "import secrets; print(secrets.token_hex(32))"
python -c "import secrets; print(secrets.token_hex(32))"
```

Edita `.env.production`:

- `CLINIC_DOMAIN`: dominio definitivo, sin protocolo, puerto ni ruta.
- `ACME_EMAIL`: correo de contacto para certificados.
- `SECRET_KEY` y `POSTGRES_PASSWORD`: dos valores aleatorios diferentes; usa
  hexadecimal para la contraseña porque se integra en la URL de PostgreSQL.
- SMTP/remitente para registro y recuperación; datos de cobro y proveedor de
  WhatsApp según la operación elegida. Sin SMTP, el registro público continúa
  respondiendo que el correo no está configurado.

El archivo real está excluido de Git y de las imágenes. Este compose no carga
`backend/.env`: las credenciales locales/Neon y sus datos no se importan por iniciar
esta configuración. Una base nueva requiere provisionar los datos y la cuenta
administrativa; las migraciones no crean credenciales administrativas predeterminadas.
El traslado de la base y de los archivos operativos debe planificarse por separado
del arranque de una instalación nueva.

## Arrancar

```powershell
docker compose --env-file .env.production -f compose.production.yaml config --quiet
docker compose --env-file .env.production -f compose.production.yaml up -d --build --wait --wait-timeout 180
docker compose --env-file .env.production -f compose.production.yaml ps
```

`config --quiet` valida sin imprimir las credenciales expandidas. Caddy obtiene
el certificado público después de arrancar; el primer acceso puede tardar mientras
valida el dominio. El ensayo local descrito abajo usa una CA local y no acredita
DNS ni emisión del certificado del dominio definitivo.

Para actualizar el código, repite `up -d --build --wait --wait-timeout 180` después
de disponer de un respaldo apropiado para la versión. La migración es un servicio
de ejecución única, y su fallo impide arrancar la API actualizada. Un rollback de
imagen no revierte automáticamente los cambios de esquema.

## Configuración de aplicación

El compose establece:

| Variable | Valor |
| --- | --- |
| `APP_ENV` | `production` |
| `DEBUG` | `false` |
| `FRONTEND_URL` | `https://CLINIC_DOMAIN` |
| `BOOKING_URL` | `https://CLINIC_DOMAIN/reservar-cita` |
| `DATABASE_URL` | PostgreSQL interno, con espera de conexión limitada a 5 s |
| `CORS_ORIGINS` | Lista JSON de orígenes adicionales; por defecto `[]` |

El origen de `FRONTEND_URL` se permite automáticamente. Producción no añade los
orígenes locales de desarrollo. Si hay otra interfaz autorizada, configura su
origen exacto, por ejemplo `CORS_ORIGINS=["https://administracion.tu-dominio.com"]`.
No se admiten comodines ni rutas. Se rechazan `DEBUG=true`, claves de ejemplo o
demasiado cortas y URLs de aplicación HTTP en modo producción.

Para Twilio, `TWILIO_PUBLIC_URL` es el origen HTTPS, sin `/api` ni rutas: las URLs
de webhook y documento existentes están disponibles directamente en ese origen.
Después de cambiar variables, recrea los servicios con `up -d`.

## Persistencia y estado

Volúmenes del proyecto `clinica-production`:

- `postgres`: base de datos.
- `uploads`: fotografías públicas.
- `clinical_private`: adjuntos privados.
- `caddy_data` y `caddy_config`: certificados y configuración persistente del proxy.

Los volúmenes se conservan al recrear contenedores. No se incluyen los archivos
locales del desarrollador en la imagen. Los archivos existentes deben copiarse a
sus volúmenes manteniendo rutas y permisos de UID/GID 10001. Los volúmenes no
sustituyen una copia de seguridad externa.

- `/health` y `/api/health`: proceso HTTP vivo, independiente de PostgreSQL.
- `/ready` y `/api/ready`: `SELECT 1` correcto; devuelven 503 si falla la conexión,
  sin revelar detalles de la base.
- Worker: heartbeat en su directorio temporal después de un ciclo exitoso;
  `python -m app.tasks.worker_health` comprueba su antigüedad. Un estado `unhealthy`
  informa del fallo; Docker Compose no reinicia por sí solo un contenedor únicamente
  por ese estado. `restart: unless-stopped` sí reinicia un proceso que termina.

```powershell
docker compose --env-file .env.production -f compose.production.yaml logs --tail 100 backend worker
docker compose --env-file .env.production -f compose.production.yaml exec -T worker python -m app.tasks.worker_health
docker compose --env-file .env.production -f compose.production.yaml exec -T backend python -m alembic current
```

Los logs de aplicación tienen rotación configurada. Para detener conservando datos:

```powershell
docker compose --env-file .env.production -f compose.production.yaml down
```

## Ensayo automatizado de esta configuración

Desde la raíz, con Docker activo:

```powershell
.\backend\.venv\Scripts\python.exe backend/scripts/check_production.py
```

El script genera secretos propios, puertos locales y un nombre de proyecto único.
Construye y arranca **el compose de producción**, con PostgreSQL temporal y HTTPS
de localhost. Comprueba:

1. Redirección a HTTPS y entrega de Angular con API `/api`.
2. CORS autorizado y rechazo de otro origen.
3. Migración hasta `head`, backend sin root y ausencia de `.env` en la imagen.
4. Worker independiente con heartbeat válido.
5. Persistencia pública y privada después de reiniciar la API.
6. Respuesta 503 de disponibilidad durante la caída de PostgreSQL, con `/health`
   aún activo, y recuperación después de volver a iniciarlo.

Al terminar elimina solo sus contenedores, red y volúmenes temporales. La imagen
`clinica-smp:production-check` permanece para repetir con `--skip-build`.

## Evidencia del 13/12/2026

- Docker Engine 29.3.1 disponible.
- `test_postgres.py --all`: **769 aprobadas, 0 fallos, 0 omitidas**, 280,98 s.
  Incluye las 29 integraciones antes omitidas, 15 comprobaciones nuevas de
  configuración y todas las correcciones anteriores de validación.
- PostgreSQL temporal migrado desde cero hasta **`20261201_28`**; contenedor y red
  retirados al finalizar.
- Imagen de producción construida con Python 3.12 y Node 22; Angular compilado
  correctamente, con advertencias existentes de tamaño inicial/CommonJS.
- `check_production.py`: **aprobado**, incluyendo HTTPS local, disponibilidad,
  worker y persistencia. Sus cinco volúmenes temporales se retiraron.
- Se corrigió un fallo real del build por descarga de fuentes externas. Un fallo
  transitorio anterior al obtener `pydantic-core` desapareció al repetir la descarga.

La publicación en el servidor definitivo requiere completar dominio, secretos,
correo y datos de la instalación. Esta evidencia corresponde al ensayo Docker local.
