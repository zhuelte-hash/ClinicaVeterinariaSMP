# WhatsApp y asistencia en ventanas emergentes — 30/11/2026

El usuario eligió **«Mensaje listo al abrir»**. Los accesos de comunicaciones y
asistencia trabajan sobre la página actual, con el contexto de la operación y
mensajes generados antes de enviarlos desde WhatsApp.

## Recorridos

- **Citas, atención, clientes, órdenes, ventas y pedidos:** el acceso contextual
  de WhatsApp abre una ventana con los avisos de esa operación. Conserva URL,
  fechas y filtros de la pantalla de origen. La ventana contextual muestra todos
  los estados para que también se encuentren los avisos ya gestionados.
- **Preparar aviso:** abre una vista emergente con número de aviso, tipo,
  operación, destinatario y texto. Desde allí se abre WhatsApp, se copia el mensaje,
  se descarga el PDF cuando corresponde y se registra la gestión manual.
- **Cliente → Preparar confirmación:** abre el mensaje completo de asistencia ya
  generado para su cita, incluida su referencia vigente y el enlace de envío a
  la clínica. Puede copiarlo o abrir WhatsApp directamente.
- **Administrador → Registrar asistencia recibida:** abre el registro sobre Citas
  o la bandeja de WhatsApp. En un contexto de cita se selecciona esa reserva; en
  la bandeja general se elige una cita futura de hoy o mañana.
- El registro carga el contacto actual de la reserva y prepara una solicitud de
  asistencia, disponible en **Mensaje listo para solicitar la asistencia**. El
  operador verifica el remitente y pega la respuesta completa recibida; el formulario
  reconoce su referencia y explica los formatos incompletos antes de habilitar el botón.
- Guardar la respuesta cierra el registro y actualiza la vista de origen. Una
  asistencia ya registrada se muestra como tal, con su fecha.

Los diálogos admiten cierre explícito y Escape, restauración de foco, pantallas
móviles y tema oscuro. Los enlaces contextuales conservan su dirección para la
apertura habitual del navegador en otra pestaña.

## Generación y registro

`GET /admin/operaciones/citas/{id}/asistencia-manual` devuelve los datos actuales,
la elegibilidad, el contacto y la solicitud preparada. Requiere Administración con edición de Citas,
respeta la sede seleccionada y usa `Cache-Control: private, no-store`.

Preparar la solicitud es una lectura: la respuesta se registra mediante el POST
existente, que valida teléfono, referencia, horario y estado. El envío se completa
pulsando **Enviar** en WhatsApp; el operador registra el mensaje efectivamente recibido.
La referencia recibida permanece como dato a pegar, diferenciada de la solicitud
que el sistema prepara para el cliente.

## Verificación ejecutada

- **97 pruebas backend aprobadas** en las suites de botones, modo manual y cierre
  funcional. Diez casos nuevos cubren preparación sin efectos, contacto actualizado,
  estados no elegibles, permisos y aislamiento por sede.
- **Compilación Angular correcta**, 631,19 kB iniciales.
- **Dos recorridos Edge aprobados**, 1440×1000 y 390×844, con API/JWT reales y
  SQLite aislada: mensajes preparados en modales, registro sin navegación,
  contacto precargado, ayuda para referencia incompleta, rechazo de otro remitente,
  restauración al cerrar, tema oscuro, PDF y conflictos de estado.
- **Dos recorridos históricos adicionales aprobados**, escritorio/móvil, adaptados
  a los nuevos diálogos de asistencia, con SMTP local y webhook firmado controlado.
- **64 comprobaciones fundamentales aprobadas** con API controlada.
- **Dos comprobaciones operativas de solo lectura** sobre la cita #36: los modales
  muestran sus avisos y asistencia existente, conservan URL/filtros y no alteran su
  fecha de asistencia, evento ni notificación. Sin errores JavaScript.

Las nueve historias previamente aceptadas conservan su cierre en
[la matriz E36](CIERRE_NUEVE_WHATSAPP_2026-11-28.md). La integración posterior de los
cierres documentados en `f5f3ffb` dejó **115 completadas, 0 parciales, 0 pendientes**;
véase [la consolidación](CONSOLIDACION_CIERRES_2026-11-30.md).
