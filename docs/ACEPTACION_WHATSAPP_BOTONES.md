# Cierre guiado de las 18 historias de WhatsApp por botones

## Consolidación de ambos grupos — 30/11/2026

Los nueve cierres locales y los nueve de WhatsApp del commit remoto `f5f3ffb`
quedan incorporados con los alcances de prueba documentados. También se incorpora
HU-018, aceptada visualmente en la rama remota. **Conteo consolidado del informe:
115 completadas, 0 parciales y 0 pendientes**. Las secciones de preparación y los
estados anteriores conservan su contexto histórico.

Detalle y precisiones de cada cierre remoto:
[CONSOLIDACION_CIERRES_2026-11-30.md](CONSOLIDACION_CIERRES_2026-11-30.md).

## Preparación de las nueve historias solicitadas — 28/11/2026

El usuario autorizó **938 304 590** para el cliente de prueba y el único
veterinario existente. Se configuró el profesional **#6** y se prepararon el
cliente **#11**, las citas **#27–#31** y sus avisos. La
[matriz E36](CIERRE_NUEVE_WHATSAPP_2026-11-28.md) contiene los accesos y los IDs
para completar los envíos de HU-032/036/039/097/098/099/104/105/106.

Verificación: **594 pruebas PostgreSQL aprobadas**, sin omisiones ni fallos, y
tres recorridos Edge con HTTP/JWT reales. En el recorrido guiado posterior, el
usuario confirmó la recepción de la bienvenida personalizada #11 y mostró su
estado `gestionado_manual`: **HU-099 y HU-104 aceptadas**. Quedan siete historias
de este grupo por comprobar en ese punto. Después confirmó la recepción del
recordatorio de 2 h **#25**, cita **#28**: **HU-032 aceptada** y tramo de 2 h de
HU-097 comprobado. Posteriormente confirmó **«SI LLEGO»** para la cancelación
**#20**, cita **#30**: **HU-036 aceptada** y cancelación de HU-098 recibida.
El usuario confirmó después **#21 y #24**, cancelaciones al veterinario desde
cliente y administración: **HU-106 aceptada**. El 30/11 confirmó **«si llegron»**
para los avisos **#40/#41**, con el horario aceptado: **HU-098 y HU-105 aceptadas**.
Tras enviar el recordatorio correcto #50, el usuario respondió **«listo»** a la
consulta de recepción y se corroboró su gestión a las 09:38: **HU-097 aceptada**.
El 30/11 el usuario confirmó el envío de la respuesta y su registro. Se comprobó
la asistencia de **#36 a las 10:33:32**, única, idempotente y visible en las tres
agendas: **HU-039 aceptada**. **Las nueve historias solicitadas están aceptadas**.

## Preparación comprobada — 26/11/2026

- Modo local configurado: `WHATSAPP_PROVIDER=manual`.
- Base de datos accesible y migración aplicada `20261124_27`.
- Teléfono institucional consultado en la API: **938 304 590**.
- 99 pruebas específicas aprobadas y dos recorridos Edge integrados aprobados.
- Aplicación iniciada en `http://localhost:8000` con frontend compilado y API
  del mismo origen. La URL del celular depende de la red; consultar `url_lan`
  en el estado de la sesión del lanzador.

Esto acredita preparación técnica. Las 18 historias mantienen su aceptación
pendiente hasta completar las acciones y confirmar los resultados reales.

## Qué necesitamos del usuario

1. Acceso a una cuenta administradora y a los roles de veterinaria/caja para
   ejecutar sus acciones. Ingresar las contraseñas en la aplicación.
2. WhatsApp o WhatsApp Web disponible para el operador que enviará los avisos.
3. Un contacto de cliente de prueba que acepte recibir los mensajes, con teléfono
   correcto en su perfil y reserva. Para avisos profesionales, un veterinario de
   prueba con su teléfono actualizado.
4. Para laboratorio y encuesta: abrir la aplicación desde el celular. Puede ser
   la dirección de red local si computadora y teléfono tienen conectividad entre
   sí. Si no la tienen, preparar una dirección HTTPS accesible.
5. Identificar las operaciones como pruebas. Los pagos que se validen y las
   ventas que se aprueben generan movimientos reales en la base utilizada.

No se necesita una cuenta Meta, Twilio, plantillas aprobadas ni un webhook para
el alcance manual. SMTP se conserva para registro público/recuperación, pero
el alta administrativa y su bienvenida no dependen de él.

## Secuencia sugerida

### 1. Bienvenida y texto personalizado — HU-099 y HU-104

1. Entrar como administrador en **Clientes → Nuevo cliente**.
2. Introducir los datos del cliente de prueba y su teléfono real autorizado.
3. Pulsar **Enviar bienvenida por WhatsApp**.
4. Preparar el aviso y revisar destinatario y texto.
5. Abrir WhatsApp y pulsar **Enviar** en el chat.
6. El receptor confirma que recibió la bienvenida con el nombre correcto.
7. Registrar gestión manual; actualizar la lista y comprobar que no apareció
   una segunda bienvenida para la misma alta.
8. Para HU-104, antes de gestionar otro aviso pendiente, guardar un texto
   personalizado en **Configuración → Comunicaciones**, consultar su vista
   previa y enviarlo. Comprobar el texto recibido y que el aviso anterior
   gestionado conserva su contenido histórico.

### 2. Cita y asistencia — HU-032, HU-097 y HU-039

1. Registrar mascota y una cita de prueba con profesional y teléfono correctos.
2. Confirmar la cita y usar **Preparar avisos programados ahora** desde
   administración.
3. Probar una cita con más de 2 y hasta 24 horas restantes: enviar el primer
   recordatorio y comprobar mascota/fecha.
4. Probar una cita con más de 0 y hasta 2 horas: enviar el segundo recordatorio.
   Cada ventana debe corresponder a una operación vigente; no basta reenviar
   el primer tramo. Los límites ya tienen pruebas automatizadas.
5. Para una cita de hoy o mañana no iniciada, el cliente responde con la
   referencia completa `ASISTIRE <id> <codigo>` recibida.
6. Administración abre **Citas → Registrar asistencia recibida**, introduce
   remitente y referencia y guarda.
7. Comprobar asistencia en cliente y agenda veterinaria; repetir el registro
   debe conservar una sola confirmación.
8. Reprogramar/cancelar una cita con un aviso anterior pendiente y comprobar
   que ya no se permite preparar ese aviso obsoleto.

### 3. Cambios de cita — HU-098, HU-105, HU-036 y HU-106

1. Confirmar una cita y enviar su aviso al cliente (primera parte de HU-098).
2. Proponer un horario nuevo; el cliente acepta. Enviar la reprogramación
   al cliente y al veterinario (HU-098 y HU-105).
3. Confirmar recepción del horario efectivo correcto, sin avisos duplicados.
4. Cancelar otra cita desde el cliente respetando la anticipación configurada,
   con motivo, y enviar los avisos al cliente y al profesional.
5. Repetir cancelación desde administración con otra cita.
6. Verificar recepción de los motivos y destinatarios correctos. Así se cubren
   HU-036, la cancelación de HU-098 y ambos orígenes de HU-106.

### 4. Atención, receta y orden — HU-050 y HU-066

1. Iniciar una atención autorizada; guardar diagnóstico y receta, cerrar.
2. Entrar al WhatsApp de esa atención y descargar el PDF de receta.
3. Abrir chat, adjuntar el PDF con el clip y enviar.
4. El cliente confirma apertura del PDF y código de orden correcto.
5. Caja abre la orden y envía código e importe con su botón contextual.
6. Comprobar que preparar/enviar el aviso no registró pago ni descontó stock,
   y que sigue existiendo una sola orden del cierre.

### 5. Seguimiento, comprobante y boleta — HU-100, HU-067 y HU-101

1. Para HU-100, usar una orden de prueba con 2 a menos de 48 horas de antigüedad,
   sin comprobante en revisión ni pago validado. Preparar y enviar seguimiento.
2. Desde **Mis pagos**, el cliente prepara la leyenda, abre WhatsApp y adjunta
   JPG/PNG/PDF del comprobante de prueba junto a esa leyenda.
3. Caja carga el archivo recibido con canal WhatsApp y verifica la orden.
4. Caja valida el pago una sola vez. Comprobar saldo, venta, caja y stock;
   repetir la acción no debe duplicar sus efectos.
5. Después del pago total, enviar confirmación y adjuntar boleta PDF.
6. Para completar HU-101 repetir sus variantes: orden liquidada, venta directa
   con cliente identificado y pedido web aprobado.
7. Comprobar que el aviso de seguimiento anterior no puede prepararse después
   del pago/comprobante/vencimiento. No alterar fechas de datos operativos para
   simular la espera: usar operaciones de prueba cuya ventana corresponda.

### 6. Vacunas — HU-056 y HU-103

1. Registrar próxima vacuna con fecha dentro del plazo configurado.
2. Probar una atención con cita y otra sin cita.
3. Preparar avisos y enviar cada recordatorio; comprobar propietario, producto
   y próxima fecha recibidos.
4. Volver a preparar avisos no debe duplicar el recordatorio de esa aplicación.
5. Cambiar próxima fecha/contacto y comprobar invalidación del mensaje anterior
   o uso del contacto vigente, según corresponda.

### 7. Laboratorio y encuesta — HU-107 y HU-108

1. Guardar/adjuntar un resultado de laboratorio y enviar su aviso contextual.
2. Desde el celular receptor abrir el enlace, iniciar sesión como propietario
   y comprobar acceso al resultado. El texto de WhatsApp no debe incluirlo.
3. Para una atención cerrada hace al menos 24 horas, preparar y enviar encuesta.
4. Abrir el enlace en el celular, responder y comprobar persistencia.
5. Intentar responder otra vez: debe rechazarse.
6. Repetir encuesta con atención con cita y sin cita para completar HU-108.

## Registro de aceptación real

Marcar solo después de comprobar todos los escenarios del bloque. Registrar
fecha e identificadores de operación sin copiar documentos privados ni tokens.

| Historia | Fecha / operación / resultado confirmado por receptor |
| --- | --- |
| HU-032 | **Aceptada — 28/11/2026.** Tras la preparación inicial del aviso #15, cita #28, el usuario mostró el recordatorio de 2 h #25 de la misma cita, con cliente, mascota, fecha 28/11/2026 13:00 y referencia completa de asistencia. Después de la indicación de enviarlo por WhatsApp, confirmó «si llego». Recepción real del recordatorio comprobada por confirmación del usuario. |
| HU-036 | **Aceptada — 28/11/2026.** Cita #30 cancelada desde cliente con motivo; aviso #20 único, también al repetir cancelación. Tras comprobar nuevamente su preparación, motivo y contacto por HTTP/Edge, el usuario siguió el envío guiado y confirmó **«SI LLEGO»**. Recepción real de la cancelación comprobada por su confirmación. |
| HU-039 | **Aceptada — 30/11/2026.** El usuario confirmó «LISTO SE ENVIO» y «YA SE REGISTRO OSEA TODO CONFORME LISTO». Asistencia de **#36 registrada a las 10:33:32**, administrador #1; un evento de asistencia y una notificación al veterinario #6. Reintento HTTP conserva fecha y unicidad. La misma confirmación se comprobó por API y en Edge real para **Administrador, Cliente y Veterinario**, sin errores JavaScript. Se corrigió previamente la apertura fuera de pantalla y el foco del formulario. |
| HU-050 | **Aceptada — cierre remoto 30/11/2026, f5f3ffb.** Receta de Chasca #9, aviso #49 y PDF enviados y abiertos en chat propio. Unicidad con cobertura técnica; alcance de prueba según consolidación. |
| HU-056 | **Aceptada — cierre remoto 30/11/2026, f5f3ffb.** Vacunación desde Nueva atención y con reserva, registros #10/#11 y avisos #61/#63 gestionados en chat propio; no duplicación e invalidación por cambio de fecha documentadas. |
| HU-066 | **Aceptada — cierre remoto 28/11/2026, f5f3ffb.** Aviso #28 de orden por S/ 50 enviado al chat propio; consulta posterior sin abonos ni venta en ese momento. |
| HU-067 | **Aceptada — cierre remoto 28/11/2026, f5f3ffb.** Prueba complementaria por etapas: comprobante cargado y validado en Caja y enviado después al chat propio con leyenda. Alcance y orden de la prueba preservados en la consolidación. |
| HU-097 | **Aceptada — 30/11/2026.** **Tramo de 2 h #25 recibido** según confirmación anterior. **Tramo de 24 h #50**, cita #36 de hoy a las 13:00, preparado y comprobado por HTTP/Edge dentro de su ventana. Tras la indicación de enviar el aviso correcto y confirmar su llegada, el usuario respondió **«listo»**. Auditoría de gestión manual: **09:38:35**, administrador #1, dentro de la ventana de más de 2 h; a las 09:40 seguía sin llegada ni atención. Ambos tramos recibidos en el alcance manual; límites e invalidación cubiertos por las regresiones E36. |
| HU-098 | **Aceptada — 30/11/2026.** **Confirmación #39** recibida («LISTO TODO OKEY»), **cancelación #20** recibida («SI LLEGO») y **reprogramación #40** recibida: el usuario confirmó **«si llegron»** al preguntar expresamente por #40/#41 y el horario 30/11 a las 13:00. #40/#41 figuran en `gestionado_manual`, comprobado por HTTP/BD. Tres tipos recibidos, con fechas/contactos y vigencia comprobados durante su preparación. |
| HU-099 | **Aceptada — 28/11/2026.** Cliente #11 con una bienvenida #11 única, abierta reiteradamente en Edge de escritorio/móvil sin duplicarse. El usuario mostró el mensaje preparado con nombre y destinatario de prueba, la bandeja con #11 en `gestionado_manual` y confirmó «si llego». El aviso histórico #6 pertenece al cliente #10, no duplica el alta #11. Se conserva como antecedente el envío de #6 comprobado el 26/11. |
| HU-100 | **Aceptada — cierre remoto 30/11/2026, f5f3ffb.** Seguimiento #66 de orden pendiente dentro de su ventana, enviado al chat propio y gestionado. Invalidación por pago con cobertura técnica. |
| HU-101 | **Aceptada — cierre remoto 30/11/2026, f5f3ffb.** Confirmación #29 y boleta PDF de la orden probada enviadas y abiertas en chat propio; gestión corroborada. Variantes de venta directa y pedido web con cobertura técnica descrita. |
| HU-103 | **Aceptada — cierre remoto 30/11/2026, f5f3ffb.** Ambos escenarios de vacunación y avisos #61/#63, preparación sin duplicados y cambio de próxima fecha con aviso #64 cancelado y #65 vigente. |
| HU-104 | **Aceptada — 28/11/2026.** Texto personalizado guardado y aplicado a la bienvenida pendiente #11, visible en la captura del usuario con el nombre del cliente sustituido. Después de registrar la gestión manual, el usuario confirmó «si llego» al consultar la recepción del texto personalizado. La conservación del contenido histórico #6 se comprobó previamente por SHA-256 antes/después. Antecedente del 26/11: vista previa personalizada de cita_confirmada. |
| HU-105 | **Aceptada — 30/11/2026.** Propuesta de #36 por el veterinario #6 y aceptación por el cliente #11, horario efectivo **30/11 a las 13:00**. Propuesta sola: **0 avisos**; tras aceptar: un aviso por destinatario. **#41** preparado y comprobado en su bandeja Edge real; gestión manual corroborada por HTTP/BD. El usuario confirmó **«si llegron»** al consultar la recepción de #40/#41 con ese horario. |
| HU-106 | **Aceptada — 28/11/2026.** Avisos únicos al veterinario #6 desde ambos orígenes, citas #30/#31. El usuario confirmó **«SI LLEGO»** para **#21**, cancelación desde cliente, y después **«SI ESTA»** al consultar la recepción de **#24**, cancelación desde administración. Motivos y contacto autorizados comprobados en la preparación HTTP; #24 revalidado a las 23:47 con respuesta 200. Ambos orígenes recibidos según confirmación del usuario. |
| HU-107 | **Aceptada — cierre remoto 30/11/2026, f5f3ffb.** Resultado ficticio de Chasca visible en el portal del propietario, aviso #67 enviado al chat propio y gestionado. Alcance local, sin otro dispositivo ni destinatario independiente acreditados. |
| HU-108 | **Aceptada — cierre remoto 30/11/2026, f5f3ffb.** Encuesta #9 persistida y reapertura con agradecimiento sin formulario. Doble respuesta 409 comprobada en datos aislados; alcance local tras retirar el punto final del enlace, según consolidación. |

Guía funcional original: `backend/PRUEBAS_WHATSAPP_BOTONES.md`.

## Reutilizar el lanzador

Desde la raíz, después de compilar el frontend:

```powershell
.\backend\.venv\Scripts\python.exe backend/scripts/configure_manual_whatsapp.py
.\backend\.venv\Scripts\python.exe backend/scripts/start_manual_app.py --session "$env:TEMP\opencode\whatsapp-nueva-sesion"
```

La carpeta de sesión debe ser nueva y su padre `opencode` debe existir. El
lanzador informa URL local y de red, conserva logs, y actualiza `FRONTEND_URL`.
No inicia el worker: para estos recorridos se pueden preparar avisos por el botón
administrativo cuando su fecha corresponda. Para detener la sesión actual:

```powershell
.\backend\.venv\Scripts\python.exe backend/scripts/start_manual_app.py --session "$env:TEMP\opencode\whatsapp-botones-20261126" --stop
```
