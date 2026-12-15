# Correcciones de seguridad y validación — 13/12/2026

## 1. Adjuntos clínicos

- El contenido se verifica como JPG, PNG, WEBP o PDF real antes de modificar la
  ficha o escribir el archivo; el MIME y el nombre enviados no determinan el formato.
- El nombre guardado es un UUID con extensión derivada del contenido detectado.
- Se conserva el máximo de 10 MB y se rechazan archivos vacíos, imágenes
  truncadas, imágenes de más de 20 millones de píxeles y PDF con contenido activo.
- La descarga firmada usa `application/octet-stream`, `Content-Disposition:
  attachment`, `Cache-Control: private, no-store`, `nosniff` y CSP restrictiva.
  Esto protege también los adjuntos históricos con extensión HTML; no convierte
  ni modifica esos archivos históricos.
- Se conservan propiedad, enlaces de diez minutos y revocación por versión de
  sesión. Si falla la transacción de un adjunto nuevo, se elimina el archivo escrito.

## 2. Contraseñas y datos de cuentas

- Se mantiene bcrypt con los hashes existentes. Todas las altas y cambios de
  contraseña usan mínimo de ocho caracteres y máximo de 72 bytes UTF-8, sin
  recortar espacios ni truncar la contraseña.
- El servicio también aplica el límite, incluso si se lo llama sin pasar por un
  esquema. Una entrada de más de 72 bytes nunca se verifica por truncamiento.
- Las contraseñas antiguas de hasta 72 bytes continúan funcionando. Si una cuenta
  tenía una contraseña que excedía ese límite y bcrypt la truncó, debe usar el
  procedimiento de recuperación/restablecimiento existente.
- Nombres de entrada normalizados antes de validar longitud; se rechazan nombres
  vacíos o de un carácter después de quitar espacios sobrantes.
- Correos de alta administrativa, edición y registro usan validación de formato
  compartida y minúsculas. No implica verificación de que el buzón exista.
- Teléfonos compartidos: de 9 a 15 dígitos, sin letras ni dígitos Unicode; admiten
  formato con `+`, espacios, paréntesis, guiones y puntos, guardando solo dígitos.
- Se rechaza colegiatura vacía o formada por espacios para el perfil veterinario.

No se requiere migración ni dependencia nueva para estas correcciones.

## 3. Validación común de archivos

La implementación está en `backend/app/services/file_validation_service.py`:

| Uso | Formatos | Máximo |
| --- | --- | --- |
| Imagen de producto | JPG, PNG, WEBP | 5 MB |
| Foto de mascota | JPG, PNG, WEBP; salida JPG de hasta 1000 × 1000 | 5 MB |
| Galería de instalaciones | JPG, PNG | 5 MB |
| Adjuntos clínicos | JPG, PNG, WEBP, PDF | 10 MB |
| Comprobantes de pedido/abono y proveedores WhatsApp | JPG, PNG, PDF | 5 MB |
| Respaldo para verificación | ZIP, validado por el verificador existente | 50 MB comprimidos |

Las subidas HTTP usan lectura acotada al límite más un byte y cierre del archivo.
Los comprobantes recibidos por proveedores también pasan por el validador común.
Las fotografías públicas nuevas se recodifican para retirar metadatos y datos
adicionales. Los comprobantes conservan sus bytes originales después de validarse.
Los PDF se inspeccionan también en objetos anidados y rechazan documentos cifrados,
vacíos, con acciones, anotaciones o adjuntos, según la política existente reforzada.

## Verificación ejecutada

- Suite backend: **725 aprobadas, 29 omitidas, cero fallos**, 159,90 s.
  Son **85 casos adicionales** respecto de las 640 pruebas aprobadas en la revisión.
- Las 29 omitidas requieren PostgreSQL aislado; Docker Desktop no tenía motor activo.
  La ejecución usó SQLite aislada y una URL PostgreSQL deliberadamente inaccesible
  para evitar conexiones a la base operativa.
- `npm run build`: correcto, con advertencias existentes de tamaño inicial
  (631,79 kB frente a 500 kB) y dependencias CommonJS.
- `check_manual_stories_ui.py`: **dos recorridos aprobados** con Edge a 1440 × 1000
  y 390 × 844, API/JWT reales y SQLite aislada; sin errores JavaScript.
- `git diff --check`: sin errores de espacios.

Regresiones nuevas: `tests/test_account_validation.py` y
`tests/test_file_validation.py`. La prueba histórica de laboratorio ahora genera
un PDF válido en lugar de enviar una cabecera ficticia; el alta de cajero usa un
correo `example.com` en lugar del dominio reservado `example.test`.

### Repetición

Desde `backend`, con variables de entorno de pruebas aisladas:

```powershell
.\.venv\Scripts\python.exe -m pytest -q -rs --tb=short
```

Con Docker Desktop activo, desde la raíz, para incluir PostgreSQL temporal:

```powershell
.\backend\.venv\Scripts\python.exe backend/scripts/test_postgres.py --all
```
