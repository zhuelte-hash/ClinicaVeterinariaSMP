# Estado consolidado de historias de usuario — E36

## Consolidación de cierres locales y remotos — 30/11/2026

**Estado consolidado: 115 completadas, 0 parciales y 0 pendientes (115 historias).**
Se integran los nueve cierres locales de citas/bienvenida/asistencia con los nueve
de recetas, vacunas, cobros, laboratorio y encuesta, más HU-018, documentados en
el commit remoto `f5f3ffb`. Se mantienen los alcances de prueba y las evidencias
de cada cierre, incluidos chat propio, acceso local y variantes con cobertura técnica.
El Word y las matrices se consolidan con esos cierres documentados; la sincronización
no se presenta como un nuevo envío ni como una nueva aceptación manual.

Detalle: [CONSOLIDACION_CIERRES_2026-11-30.md](../docs/CONSOLIDACION_CIERRES_2026-11-30.md).
Las secciones siguientes conservan la evidencia histórica de cada rama. Sus cifras
de avance y las referencias a cierres aún parciales corresponden a aquel momento.

**Bloque local integrado: commit `6a14191`.**

## Mejora de interacción posterior al cierre — 30/11/2026

El usuario eligió **mensaje listo al abrir**. Se implementaron diálogos para los
accesos contextuales de WhatsApp, la vista del mensaje preparado, el registro de
asistencia y el mensaje del cliente. Incluyen contacto precargado, solicitud preparada,
ayuda para referencias incompletas y actualización de la página de origen sin navegar.
Nuevo GET privado de contexto de asistencia para Administración, con edición de Citas y sede, sin
registrar ni encolar por abrir. **97 pruebas backend aprobadas**, compilación correcta,
cuatro recorridos Edge aislados y 64 comprobaciones fundamentales aprobadas. Dos
recorridos reales de solo lectura, escritorio/móvil, conservaron la asistencia y
unicidad de #36. Documentación en
[MEJORA_MODALES_WHATSAPP_2026-11-30.md](../docs/MEJORA_MODALES_WHATSAPP_2026-11-30.md).
Las nueve historias solicitadas mantienen su aceptación y el conteo **105/10/0**.

## E36 — Nueve historias de citas y bienvenida (28/11/2026)

HU-032, HU-036, HU-039, HU-097, HU-098, HU-099, HU-104, HU-105 y HU-106:
preparación operativa completada con el único veterinario existente **#6**, el
cliente de prueba **#11** y el teléfono **938 304 590**, autorizado por el usuario
para ambos perfiles. Citas de prueba **#27–#31** y avisos identificados para cada
recorrido en [la matriz E36](../docs/CIERRE_NUEVE_WHATSAPP_2026-11-28.md).

- Alta administrativa y bienvenida única #11; texto personalizado aplicado al
  mensaje pendiente. La bienvenida histórica gestionada #6 conservó su contenido.
- Recordatorios #14/#15 con referencias completas; reprogramación aceptada y
  avisos al cliente/profesional; cancelaciones desde ambos orígenes sin duplicación.
- Consulta de disponibilidad optimizada: máximo de **cinco SELECT** en la nueva
  regresión, preservando horarios, descansos, bloqueos y citas activas.
- **594 pruebas aprobadas, 0 omitidas, 0 fallos**, PostgreSQL 15 temporal, 169,82 s.
  Contenedor y red de pruebas eliminados y limpieza comprobada.
- **Tres recorridos Edge con API HTTP/JWT reales**, en administración de escritorio
  y móvil y en veterinaria; sin errores JavaScript ni desbordamiento horizontal.

**Aceptación guiada — 28/11/2026:** el usuario mostró la bienvenida personalizada
**#11** preparada y después en `gestionado_manual`, y confirmó **«si llego»** al
preguntar por la recepción del texto. **HU-099 y HU-104 completadas** en el alcance
manual; bienvenida única e historial #6 conservados según la verificación E36.
Después mostró el recordatorio de 2 h **#25**, cita **#28**, con fecha, mascota y
referencia completa, y confirmó **«si llego»** tras la indicación de enviarlo:
**HU-032 completada**. En **HU-097** queda comprobada la recepción del tramo de
2 h; conserva pendiente la del tramo de 24 h con una cita en su ventana.
Posteriormente confirmó **«SI LLEGO»** para la **cancelación #20**, cita **#30**:
**HU-036 completada** y aviso de cancelación de HU-098 recibido. Esta última
conserva pendientes confirmación y reprogramación vigentes.
El usuario confirmó también **#21** («SI LLEGO») y **#24** («SI ESTA»), avisos al
veterinario por cancelación desde cliente y administración: **HU-106 completada**.
El **30/11** el usuario confirmó **«si llegron»** para **#40/#41**, tras consultar
ambas recepciones con el horario aceptado: **HU-098 y HU-105 completadas**. Así,
HU-098 tiene confirmación #39, reprogramación #40 y cancelación #20 recibidas.
El usuario respondió también **«listo»** al consultar la llegada del recordatorio
correcto **#50**; se corroboró su gestión manual a las **09:38:35**, dentro de la
ventana de 24 h. **HU-097 completada**, con ambos tramos recibidos.
Finalmente el usuario confirmó el envío de la respuesta y el registro conforme.
Se corroboró **#36 con asistencia a las 10:33:32 del 30/11**, única, idempotente
y visible en las tres agendas: **HU-039 completada**.
Conteo actualizado: **105 completadas, 10 parciales, 0 pendientes**. Las **nueve
historias solicitadas están completadas** en el alcance manual acordado.

**Continuidad comprobada el 28/11 a las 22:45 (Perú):** el usuario mostró #28 en
No asistió; #27/#28/#29 ya están en ese estado y #30/#31 siguen canceladas.
Se preparó por API la nueva **cita #33, confirmada para el 30/11 a las 10:00**,
con el mismo cliente, mascota y profesional; aviso de confirmación **#34** pendiente
de recepción. No hay franjas disponibles para el 29/11. El registro de asistencia
de #33 se habilita el **29/11 a las 00:00**, y su recordatorio de 24 h desde las
**10:00** de ese día. Edge real comprobó los filtros de Citas y el texto/enlace
de #34 sin errores JavaScript. La reprogramación para HU-098/HU-105 deberá usar
una cita futura; el caso inicial #29 ya caducó. Conteos de aceptación conservados.

**Continuidad comprobada, 28/11 a las 23:03:** el aviso #34 se canceló porque la cita
#33 ya tiene el proceso #6 en atención, iniciado a las 22:50. La pantalla del
usuario conservaba el estado anterior de la lista. Se preparó la **cita #34,
confirmada para el 30/11 a las 10:30**, sin llegada ni atención, y su **aviso #35**.
Edge real corroboró estado, fecha y contacto del nuevo aviso. La asistencia de
#34 se habilita el **29/11 a las 00:00**, y su tramo de 24 h desde las **10:30**.
Recepción de #35, asistencia y tramo de 24 h todavía pendientes; conteos sin cambios.

**Actualización tras el segundo rechazo:** #34 fue atendida y su proceso #7 se
cerró a las 23:09, por lo que #35 también se canceló. El usuario informó «NADA».
Se corrigieron el motivo genérico al repetir la preparación y el refresco de la
bandeja tras HTTP 409 al abrir/gestionar: retira las acciones obsoletas y conserva
el motivo. **87 pruebas backend aprobadas**, cuatro regresiones nuevas, compilación
Angular correcta y **dos recorridos Edge** aprobados en escritorio/móvil con API
y SQLite aislada. Comprobación operativa adicional: #35 cancelado sin acciones y
**cancelación #20 vigente**, preparada con motivo y teléfono autorizado. Siguiente
paso en ese momento: comprobar su recepción, que el usuario confirmó después.
HU-039 y el tramo de 24 h necesitan una nueva cita elegible, porque #33/#34 ya
recibieron atención. A las 23:33 se revalidaron **#21/#24**, cancelaciones al
veterinario por ambos orígenes: HTTP 200, motivo incluido y contacto autorizado.
Después el usuario confirmó **«SI LLEGO»** para **#21**, cancelación al veterinario
desde cliente. El **#24**, desde administración, se revalidó por HTTP a las 23:47
con motivo y contacto autorizados, y después el usuario confirmó **«SI ESTA»**.
**HU-106 completada** con ambos orígenes recibidos. Conteo actual: **101/14/0**.

**Nueva continuidad, 28/11 a las 23:55:** cita **#35**, confirmada para el
**30/11 a las 11:00 (Perú)**, mismo cliente #11, mascota #7 y profesional #6,
sin llegada ni atención. Motivo identificado como prueba de mensajes. Su
**confirmación #39** se preparó por HTTP/Edge con fecha y teléfono correctos;
recepción pendiente. Después se probará la propuesta/aceptación de reprogramación
para HU-098/HU-105. Con el horario inicial, el registro de asistencia se habilita
el **29/11 a las 00:00** y el tramo de 24 h desde las **11:00**. Se revalidarán
referencias y ventanas si cambia el horario. Conteos conservados: **101/14/0**.

**Continuidad 29/11, 00:05:** el usuario confirmó **«LISTO TODO OKEY»** tras el
envío de #39; su gestión manual se corroboró a las 00:01. HU-098 tiene confirmación
y cancelación recibidas. Se preparó la solicitud **#36**, propuesta por el veterinario
y aceptada por el propietario, del **30/11 a las 11:30** a las **13:00**. La propuesta
sola no generó avisos; tras aceptar hay uno por destinatario: **#40 al cliente**
y **#41 al profesional**. Ambos preparados por HTTP y comprobados en sus bandejas
Edge reales, sin errores JavaScript. Cita #35 y texto histórico gestionado de #39
conservados. Restan recibir #40 para HU-098 y #41 para HU-105; conteos **101/14/0**.

**Continuidad 30/11, 09:27:** tras corroborar #40/#41 gestionados y la confirmación
expresa del usuario, se cerraron HU-098/HU-105. #35 ya está Atendida; se continúa
con **#36, Reprogramada para hoy a las 13:00**, sin llegada ni atención. Su
**recordatorio de 24 h #50** se preparó por HTTP/Edge, con unas 3,5 h restantes,
contacto autorizado y referencia coincidente con el portal. El botón **Registrar
asistencia recibida #36** está visible. Restan recepción de #50 en su ventana
de más de 2 h (**antes de las 11:00**, Perú) y respuesta/registro de asistencia.
Conteo vigente: **103/12/0**, siete de las nueve historias solicitadas aceptadas.

**Avance 30/11, 09:40:** tras aclarar la diferencia entre el aviso financiero #36
y el recordatorio **#50 de la cita #36**, el usuario confirmó su llegada con
«listo». #50 figura gestionado y su auditoría registra **09:38:35**, administrador
#1. **HU-097 completada**. La cita #36 sigue reprogramada a las 13:00, sin llegada,
atención ni asistencia registrada; resta el mensaje real ASISTIRE y su registro
en **Administrador → Citas → Registrar asistencia recibida #36**. Conteo **104/11/0**.

**Corrección HU-039, 30/11:** se reprodujo el formulario abierto fuera de pantalla
tras pulsar Registrar asistencia (posición 1924 px en ventana de 1000 px). Citas
ahora desplaza al formulario y enfoca el teléfono después del render. Compilación
correcta y **dos recorridos Edge** aprobados en escritorio/móvil, incluidas visibilidad,
foco y registro persistido con datos aislados. En la aplicación real se comprobaron
formulario en vista, teléfono enfocado, referencia vigente y botón habilitado con
datos válidos; a las **10:10** la asistencia real seguía sin registrar. Resta la
respuesta física y su registro por el usuario. Conteo conservado **104/11/0**.

**Cierre final, 30/11 a las 10:46:** tras «LISTO SE ENVIO» y «YA SE REGISTRO OSEA
TODO CONFORME LISTO», se verificó la asistencia de **#36 a las 10:33:32**, autor
administrador #1. **Un evento #34 y una notificación #60 al veterinario #6**.
Repetir el registro conserva la fecha y no duplica efectos. HTTP y **tres vistas
Edge reales** corroboraron la misma confirmación para Administrador, Cliente y
Veterinario, sin errores JavaScript. **HU-039 completada; 9 de 9 solicitadas aceptadas**.
El informe vigente registra **105/10/0**; matriz de evidencia en
[CIERRE_NUEVE_WHATSAPP_2026-11-28.md](../docs/CIERRE_NUEVE_WHATSAPP_2026-11-28.md).
**Bloque remoto integrado: commit `f5f3ffb`; evidencias históricas previas a la consolidación.**

## E36 — Cierre manual de HU-108 — 30/11/2026

HU-108 pasa a **Completada para el recorrido local de prueba del usuario**.
Tras solicitar reabrir el mismo enlace, el usuario aportó la captura con
«Gracias. Tu respuesta ya fue registrada.» y sin formulario ni botón para
enviar otra valoración. Complementa la respuesta persistida de la encuesta `#9`
y el aviso `#59` en `gestionado_manual`, confirmados por consulta de solo lectura.
El rechazo HTTP 409 de una segunda respuesta tiene además cobertura integrada
aprobada en esta sesión con datos aislados; no se envió una segunda respuesta
contra la base operativa. El recorrido local requirió retirar el punto final
del enlace. No se acredita acceso desde otro dispositivo ni recepción independiente;
la captura de WhatsApp de la encuesta mostraba el mensaje preparado para envío,
no una burbuja ya enviada. La gestión manual es la declarada por el operador.

**Estado actualizado: 106 completadas, 9 parciales y 0 pendientes (115 historias).**
Las cuatro historias trabajadas (HU-100, HU-101, HU-107, HU-108) tienen cierre
registrado en sus alcances de prueba descritos. Del grupo de nueve del usuario:
**9 completadas y 0 por completar**. Las nueve parciales restantes corresponden
al grupo de su compañera: HU-032, HU-036, HU-039, HU-097, HU-098, HU-099,
HU-104, HU-105 y HU-106. El Word aún requiere incorporar estos cierres E36.
Los conteos y estados siguientes son históricos.

## E36 — Respuesta manual de encuesta HU-108 — 30/11/2026

El usuario confirmó que registró la encuesta. Una consulta de solo lectura
confirmó encuesta `#9`, atención `#9`, respondida, valoración 3 y comentario
«buena»; el aviso `#59` quedó `gestionado_manual`. La captura previa muestra
el formulario accesible después de corregir el enlace: la encuesta estaba vigente
y el token correcto respondía HTTP 200, mientras que añadir el punto final del
mensaje daba HTTP 404. Falta comprobar manualmente la reapertura del mismo enlace
y que no se ofrezca una segunda respuesta. HU-108 conserva su estado parcial.

## E36 — Cierre manual de HU-107 — 30/11/2026

HU-107 pasa a **Completada para el recorrido manual de prueba en chat propio
y acceso local del propietario**. Las capturas documentadas abajo muestran el
resultado ficticio de Chasca en la cuenta del propietario y el aviso enviado
por WhatsApp con el enlace local. La captura final muestra «Gestión manual
registrada» y «Laboratorio disponible · #67» como `gestionado_manual`, estado
confirmado por consulta posterior de solo lectura. Atención `#11`, paciente `#6`.
El alcance probado es esta computadora y el chat propio, sin acreditar acceso
desde otro dispositivo ni recepción por un destinatario independiente.

**Estado actualizado: 105 completadas, 10 parciales y 0 pendientes.**
Del grupo del usuario: **8 completadas** (HU-050, HU-056, HU-066, HU-067,
HU-100, HU-101, HU-103, HU-107) y **1 por completar** (HU-108).
El Word aún requiere incorporar estos cierres. Los conteos siguientes son históricos.

## E36 — Visualización manual del resultado de Chasca — HU-107

La captura posterior a la corrección muestra `/mis-mascotas` en la sesión del
propietario usada por el usuario, con «Resultados de laboratorio de chasca»,
«Vacunacion · Atención #11» y el texto «PRUEBA HU-107 — SIN VALIDEZ CLÍNICA».
Queda acreditada la visualización manual del resultado de prueba en el portal.
Una captura posterior muestra el mensaje de resultados de Chasca enviado a las
6:55 p. m. en el chat propio identificado como «Tú», con el enlace
`http://localhost:4200/mis-mascotas`. Se acredita el envío humano al chat propio
y la consulta del resultado en esta computadora, no acceso desde otro dispositivo
ni recepción por un destinatario independiente. Falta confirmar la gestión manual
del aviso `#67`. HU-107 sigue parcial.

## E36 — Corrección del portal del propietario para HU-107 — 30/11/2026

La prueba manual detectó que `/mis-mascotas` solo mostraba la ficha y el carnet:
faltaba la presentación de resultados aunque existía el historial autorizado en
la API. Se añadió una sección de laboratorio por mascota con resultados escritos,
resultados e interpretaciones de órdenes y descarga de adjuntos de laboratorio.
Usa el historial restringido al propietario y permite actualizar o reintentar.

Verificación: compilación Angular correcta; 3 pruebas backend de laboratorio
aprobadas y 2 recorridos Edge integrados aprobados (1440×1000 y 390×844).
Los recorridos comprueban visualización del texto con la cuenta del dueño,
actualización y ausencia del resultado para otro propietario, sin errores JS
ni desbordamiento. Usan API/JWT reales y SQLite aislada; no son una nueva
aceptación manual ni prueba de envío WhatsApp. HU-107 sigue parcial hasta
completar el recorrido del usuario con el aviso `#67` y Chasca.

## E36 — Cierre manual de HU-101 — 30/11/2026

HU-101 pasa a **Completada para el recorrido manual de prueba en chat propio
de la orden probada**. Las capturas documentadas abajo acreditan el texto de
confirmación, el envío de `aviso-29.pdf` y su apertura desde WhatsApp.
La última captura muestra «Pago y boleta · #29» en `gestionado_manual`;
una consulta posterior de solo lectura confirmó ese mismo estado.
No se acredita recepción por destinatario independiente ni un nuevo recorrido
manual de venta directa y pedido web; esos escenarios conservan cobertura técnica.

**Estado actualizado: 104 completadas, 11 parciales y 0 pendientes.**
Del grupo del usuario: **7 completadas** (HU-050, HU-056, HU-066, HU-067,
HU-100, HU-101, HU-103) y **2 por completar** (HU-107, HU-108).
El Word aún requiere incorporar estos cierres. Los conteos siguientes son históricos.

## E36 — Avance manual de HU-101 — 30/11/2026

Las capturas muestran el aviso `#29` preparado para Berlin con la orden
`OC-445F587F99E1`, la descarga local de `aviso-29.pdf` y después ese archivo
abierto desde el visor de WhatsApp Web, identificado como «Tú», a las 6:35 p. m.
El PDF es legible y muestra el comprobante interno `B001-00000011`, cliente
Berlin, estado PAGADA, total S/ 50.00 y una consulta veterinaria.
Esto acredita envío y apertura del archivo en el chat propio de prueba.
Una captura adicional del chat propio muestra también el mensaje de confirmación
enviado a las 6:34 p. m., con la orden `OC-445F587F99E1`, seguido del PDF
`aviso-29.pdf` a las 6:35 p. m. Falta confirmar el registro de gestión manual
del aviso `#29`. HU-101 conserva su estado parcial; no cambian los conteos.

## E36 — Cierre manual de HU-100 — 30/11/2026

HU-100 pasa a **Completada para el recorrido manual de prueba en chat propio**.
Tras el envío documentado abajo, la nueva captura muestra «Gestión manual
registrada». La consulta posterior de solo lectura confirmó el aviso `#66`
en estado `gestionado_manual`. La orden de prueba fue `OC-4A551D843EDC`,
por S/ 45.00, pendiente y sin pago/comprobante en la comprobación previa.
El cierre acredita el envío por botones al chat propio y su gestión en el sistema;
no una recepción por destinatario independiente ni un transporte automático.
La invalidación por pago conserva la evidencia automatizada, sin nueva prueba manual.

**Estado actualizado: 103 completadas, 12 parciales y 0 pendientes.**
Del grupo del usuario: **6 completadas** (HU-050, HU-056, HU-066, HU-067,
HU-100, HU-103) y **3 por completar** (HU-101, HU-107, HU-108).
El Word todavía requiere incorporar los cierres E36. Los conteos siguientes
son históricos.

## E36 — Avance manual de HU-100 — 30/11/2026

La captura del usuario muestra el aviso `#66` preparado para benito, con la
orden `OC-4A551D843EDC` y el importe S/ 45.00. Una consulta previa de solo
lectura confirmó la orden `#7` pendiente, sin pago ni comprobante y con 4,8
horas de antigüedad, dentro de la ventana de 2 a menos de 48 horas.

La captura posterior muestra ese mismo mensaje enviado a las 6:28 p. m. en
WhatsApp Web al chat propio identificado como «Tú». Acredita el envío humano
al chat propio de prueba; no acredita recepción por un destinatario independiente.
Falta confirmar el registro de gestión manual del aviso `#66` en la aplicación.
No se registra aún un cierre de HU-100 ni se modifican los conteos consolidados.
La invalidación del aviso al registrar un pago tiene cobertura automatizada
aprobada en esta sesión; no se presenta como un nuevo recorrido manual.

## E36 — Cierre manual de HU-056 y HU-103, vacunación de Chasca — 30/11/2026

HU-056 y HU-103 pasan a **Completadas para el recorrido manual de prueba en
chat propio**, aceptado por el usuario tras las comprobaciones siguientes:

- Desde Nueva atención: registro clínico `#10`, vacuna `#1` y aviso `#61`.
- Con reserva previa: cita `#40`, registro clínico `#11`, vacuna `#2` y aviso `#63`.
- Las capturas muestran ambos mensajes en el chat propio de WhatsApp con Benito,
  Chasca y próxima fecha `02/12/2026`; los avisos `#61` y `#63` quedaron en
  `gestionado_manual`.
- La preparación repetida mostró **0 nuevos** y la bandeja de próximas vacunas
  pendientes quedó vacía, sin duplicar los recordatorios gestionados.
- Al cambiar la próxima fecha de la vacuna `#2` a `01/12/2026` se generó el aviso
  pendiente `#64`. Al cambiarla a `03/12/2026`, ese aviso quedó `cancelado` con
  motivo de cambio de fecha. El nuevo aviso `#65` se preparó con `2026-12-03`.
  Su preparación no se registra como envío ni como gestión manual.

Evidencia: capturas aportadas por el usuario en esta conversación y aceptación
expresa de la prueba. El alcance acreditado es el envío humano por botones a un
chat propio de prueba. Verificación técnica: **68 pruebas aprobadas** del flujo
de vacunación, edición de próxima fecha y avisos; compilación del frontend correcta.

**Estado actualizado: 102 completadas, 13 parciales y 0 pendientes.**
Del grupo del usuario: **5 completadas** (HU-050, HU-056, HU-066, HU-067, HU-103)
y **4 por completar** (HU-100, HU-101, HU-107, HU-108).
Este cierre queda registrado en este archivo; el informe Word aún requiere
incorporar los cierres E36. Los conteos de las secciones siguientes son históricos.

## E36 — Cierre manual de HU-050, receta de chasca — 30/11/2026

HU-050 pasa a **Completada para el recorrido manual de prueba en chat propio**.
Las capturas aportadas por el usuario muestran la receta del registro clínico
`#9` de chasca, el aviso de receta y orden `#49` y la orden
`OC-EEB8C0BFF185`. Se descargó `aviso-49.pdf`, se envió junto al mensaje
preparado en el chat propio de WhatsApp y se abrió el PDF desde ese chat.
El documento abierto conserva el paciente, el código de orden y el producto
ficticio «HU-050 — NO ADMINISTRAR». La captura final de la aplicación muestra
«Gestión manual registrada» en el contexto de la atención `#9`.

La evidencia acredita envío y apertura en chat propio, no recepción por un
destinatario independiente ni transporte automático. No se consultó la base de
datos en esta sesión para comprobar unicidad de la orden; esa comprobación no
se presenta como nueva evidencia. La verificación técnica ejecutada fue
`tests/test_priority_partial_progress.py -k "prescription or private_pdf"`:
**8 aprobadas, 19 deseleccionadas, 0 fallos**.

**Estado actualizado: 100 completadas, 15 parciales y 0 pendientes.**
Del grupo del usuario: **3 completadas** (HU-050, HU-066, HU-067) y
**6 por completar** (HU-056, HU-100, HU-101, HU-103, HU-107, HU-108).
El informe Word aún requiere incorporar los cierres E36. Los conteos de las
secciones siguientes son antecedentes históricos.

## E36 — Aceptación de HU-067 y avance individual — 28/11/2026

HU-067 pasa a **Completada** para el recorrido manual de prueba aceptado por el
usuario. Tras la carga, visualización y validación en Caja documentadas abajo,
el usuario envió una imagen de prueba en su chat propio de WhatsApp, con la
leyenda de la orden y S/ 50.00. La captura muestra el envío y la leyenda; después
de las instrucciones para descargar y abrir el archivo respondió «LISTO».
La imagen enviada es una captura del chat, sin valor bancario. El transporte se
probó después de validar el pago, como comprobación complementaria por etapas;
no se acredita un nuevo recorrido de recepción antes de carga ni un destinatario
independiente. La consulta ya documentada confirmó un abono y una venta asociados.

**Estado consolidado: 99 completadas, 16 parciales y 0 pendientes.** El informe
Word aún requiere incorporar los cierres E36.

De las nueve historias asignadas al usuario: **2 completadas** (HU-066, HU-067)
y **7 por completar** (HU-050, HU-056, HU-100, HU-101, HU-103, HU-107, HU-108).
El usuario solicita continuar únicamente con este grupo. El grupo de su compañera
es HU-032, HU-036, HU-039, HU-097, HU-098, HU-099, HU-104, HU-105 y HU-106.
HU-018 se cerró antes de esta distribución y no forma parte de sus nueve.

## E36 — Avance de HU-067 — 28/11/2026

El usuario cargó una imagen como comprobante de la orden `OC-445F587F99E1`
desde Caja, con canal WhatsApp y medio Yape. Las capturas muestran el saldo
S/ 50.00 antes de validar y S/ 0.00 después, el pago validado y la descarga de
boleta disponible. El usuario confirmó: «si vi la imagen que subi».
La consulta posterior a la base de datos confirmó orden pagada, un único abono
validado de S/ 50.00 con comprobante y una única venta asociada (id 11).
El registro quedó sin código de operación. No se volvió a ejecutar la validación
para probar idempotencia; se conserva la cobertura técnica histórica.
Falta confirmar que la imagen se envió y recibió por WhatsApp antes de cargarla
en Caja. HU-067 conserva su estado Parcial hasta acreditar ese paso del recorrido.

## E36 — Prueba de HU-066 — 28/11/2026

**Estado actual: 98 completadas, 17 parciales y 0 pendientes (115 historias).**

HU-066 pasa de **Parcial** a **Completada** en el alcance manual por botones.
Se creó el cliente de prueba Berlin y la orden `OC-445F587F99E1`, por una
consulta veterinaria de S/ 50.00. El usuario abrió desde el detalle la bandeja
filtrada de la orden y el aviso de orden de pago #28. Su captura posterior
muestra en WhatsApp Web el mensaje enviado en el chat propio de Berlin (Tú),
con el código correcto, S/ 50.00 y la instrucción de adjuntar el comprobante.
La evidencia corresponde a un envío al chat propio de prueba, no a un
destinatario independiente ni a un despacho automático.

Después del envío se consultó la base de datos: estado pendiente, abonado
S/ 0.00, saldo S/ 50.00, cero abonos y ninguna venta asociada. La orden solo
contiene un servicio, sin productos sobre los que descontar stock. La cobertura
técnica de stock de las revisiones anteriores se conserva como antecedente.
HU-067 permanece parcial: aún falta probar la recepción y validación del
comprobante. El informe Word aún requiere incorporar estos cierres E36.

## E36 — Aceptación de HU-018 — 28/11/2026

**Estado tras este cierre: 97 completadas, 18 parciales y 0 pendientes (115 historias).**

HU-018 pasa de **Parcial** a **Completada** por aceptación explícita del usuario:
«ya esta completa esa historia sobre la fachada». La captura compartida en la
conversación muestra la galería pública con el contador de diez fotografías,
la fachada de la clínica, el equipo y una mascota, con sus botones de ampliación.
Esta aceptación complementa las verificaciones técnicas históricas de la galería.
No se registra una nueva prueba del visor ni de las imágenes fuera de la captura.

Las 18 historias restantes corresponden a WhatsApp y conservan su aceptación
pendiente según `PRUEBAS_WHATSAPP_BOTONES.md`. Los conteos y referencias a HU-018
pendiente en las secciones siguientes son antecedentes históricos. Este cierre
se registra aquí; el informe Word aún requiere incorporar esta aceptación.

## Revisión del sistema — 26/11/2026

| Comprobación ejecutada | Resultado |
| --- | --- |
| `backend/scripts/test_postgres.py --all --port 55433` | **593 aprobadas, 0 omitidas y 0 fallos**, 177,86 s; PostgreSQL 15 temporal y migraciones hasta `20261124_27`. |
| `frontend`: `npm run build -- --progress=false` | Correcto; 630,46 kB iniciales. Persisten los avisos de presupuesto y dependencias CommonJS. |
| `backend/scripts/check_manual_stories_ui.py` | **2 recorridos Edge aprobados**, 1440×1000 y 390×844, API/JWT reales y SQLite aislada; sin errores JavaScript ni desbordamiento en las bandejas comprobadas. |
| `backend/scripts/check_fundamental_stories_ui.py` | **64 comprobaciones aprobadas** con API controlada en escritorio/móvil; sin errores JavaScript. |
| `backend/scripts/check_communications.py` | WhatsApp en modo manual; faltan `SMTP_HOST` y `MAIL_FROM` para repetir registro público/recuperación con correo real en este entorno. |

Se corrigió el bloqueo del ejecutor de pruebas cuando otro entorno ocupa `55432`:
`--port` configura de forma consistente Docker, Alembic y las tres conexiones de
prueba. Cinco casos nuevos verifican puerto predeterminado/personalizado, aislamiento
de la configuración operativa, rechazo de puertos inválidos y limpieza tras un
fallo de migración. El contenedor y la red `clinica-tests` se eliminaron al finalizar;
la eliminación se comprobó con Docker.

El conteo de aceptación sigue en **96 completadas, 19 parciales y 0 pendientes**.
Las 18 historias de WhatsApp requieren los recorridos de recepción y aceptación
del usuario de E35; HU-018 requiere su confirmación visual final de la galería.
Las pruebas de interfaz no enviaron mensajes externos.

## E35 — WhatsApp por botones (25/11/2026)

El usuario confirmó el alcance **WhatsApp solo con botones**, con envío humano y
prueba de usuario posterior a la implementación. Las 18 historias de WhatsApp
quedan implementadas para ese alcance. La aceptación final se registra al ejecutar
[PRUEBAS_WHATSAPP_BOTONES.md](PRUEBAS_WHATSAPP_BOTONES.md).

- Accesos contextuales desde citas, atención/registros clínicos, clientes, órdenes,
  últimas ventas y pedidos web aprobados. Filtros por operación, sede y permisos.
- Botones para preparar, abrir WhatsApp directamente, copiar texto, descargar PDF
  y registrar gestión manual.
- HU-032/HU-039/HU-097: ambos recordatorios incluyen la referencia completa de
  asistencia, actualizada al preparar y válida para el registro administrativo.
- HU-104: preparar un aviso pendiente aplica el texto personalizado actual; el
  historial gestionado conserva el contenido anterior.
- HU-107/HU-108: enlaces preparados con la dirección de la sesión actual, conservando
  autorización y token de encuesta. La dirección debe ser accesible al destinatario.
- HU-099: alta de cliente por administración y botón de bienvenida, sin dependencia
  de SMTP para ese recorrido. El registro público mantiene su verificación por correo.
- Preparar avisos por fecha trabaja en la sede seleccionada, informa nuevos avisos
  y no procesa transportes ni cambia citas/órdenes por vencimiento.

Los criterios anteriores de automatización quedan como antecedentes. El criterio
vigente es el recorrido manual por botones. En el informe, **Parcial** conserva la
aceptación final pendiente; el avance de implementación de estas 18 historias es
**listo para prueba de usuario**. HU-018 conserva su situación independiente.

### Verificación técnica E35

- Suite backend completa con PostgreSQL 15 temporal: **588 aprobadas, 0 omitidas,
  0 fallos**; 158,10 s. Se ejecutaron las 29 integraciones antes omitidas mediante
  `backend/scripts/test_postgres.py --all`, con migraciones hasta `20261124_27`.
  Contenedor y red de `clinica-tests` eliminados y limpieza verificada al terminar.
  La ejecución inicial sin PostgreSQL obtuvo 559 aprobadas y 29 omitidas (112,02 s).
- **13 casos nuevos** en `tests/test_whatsapp_buttons.py`: referencias de ambos
  recordatorios, cambio de contacto, textos pendientes/histórico, origen de enlaces,
  filtros de órdenes/ventas y preparación de avisos sin transportes ni vencimientos.
- Frontend: `npm run build -- --progress=false` correcto; 630,46 kB iniciales,
  con avisos de presupuesto y CommonJS.
- **2 recorridos Edge integrados** en 1440×1000 y 390×844, con API/JWT reales y
  SQLite aislada: filtros desde citas/órdenes, apertura directa, copia, asistencia,
  PDF de receta/boleta y encuesta con origen actual. Sin errores JavaScript ni
  desbordamiento horizontal en las bandejas comprobadas.
- Word **3.19/E35** actualizado, conservando las 115 historias y los estados de
  aceptación. Las historias ajenas a WhatsApp y los demás archivos internos del
  paquete Word se conservan; respaldo previo guardado en la carpeta temporal.

## Estado contrastado E34 (histórico)

Fuentes: `Informe_Historias_Usuario_SMP delcy.docx` (versión 3.18 / E34), código,
pruebas HTTP/JWT, recorridos integrados Edge y configuración institucional
comprobados el 24/11/2026. La aceptación externa de correo E33 se conserva como
antecedente del 23/11/2026.

Las 115 filas de historias del informe contienen **96 completadas, 19 parciales
y 0 pendientes**. Los conteos menores que aparecen en evidencias anteriores son
históricos. No se identificaron nuevas historias pendientes en el informe vigente.

Las 19 parciales tienen implementación documentada y cobertura automatizada.
El usuario eligió WhatsApp normal con envío manual y proporcionó **938304590**.
Su cierre conserva la aceptación real de cada historia; aprobar pruebas locales,
abrir un chat o declarar gestión manual no acredita recepción automática.

## Avance E34 — 24/11/2026

- Teléfono institucional guardado: **938 304 590**, `https://wa.me/51938304590`.
  Contacto público centralizado en portada, cabecera, pie, contacto, servicios,
  botón flotante, compras y enlaces del cliente.
- Bandejas **WhatsApp manual** en `/admin/comunicaciones`,
  `/veterinario/comunicaciones` y `/caja/comunicaciones`, con sede y permisos.
  Veterinaria accede a casos propios y derivaciones aceptadas; caja a avisos
  financieros. Los listados omiten el contenido privado y los tokens.
- HU-039: referencia versionada en el mensaje del cliente. Administración →
  Citas registra teléfono y referencia recibidos; confirmación única persistida,
  autor en auditoría/historial y notificación interna al veterinario.
- HU-098/HU-105/HU-106 revalidan estado, horario, último aviso, profesional,
  sede y contactos. Los cambios posteriores invalidan mensajes pendientes.
- HU-056/HU-103 revalidan vacuna, propietario, fecha, clave y plazo. La espera
  por política puede recuperarse y una fecha cambiada genera otro aviso.
- Avisos programados preparables desde la interfaz o worker; receta/boleta PDF
  autenticadas y gestión manual auditada. Compatibilidad con referencias de pago antiguas.
- HU-018: fachada real publicada idempotentemente, conservando las otras nueve
  fotos del entorno; resta la confirmación visual final del usuario.

### Verificación E34

| Comprobación | Resultado |
| --- | --- |
| Suite backend | **515 aprobadas, 24 omitidas, 0 fallos**; 122,34 s. Las omitidas requieren PostgreSQL aislado y Docker estaba inactivo. |
| Casos nuevos E34 | **42** en `tests/test_manual_story_completion.py`: contacto, asistencia, permisos/sede/caso, derivaciones, avisos vigentes, vacunas, bienvenida, recordatorios, comprobantes y boletas. |
| Frontend | `npm run build -- --progress=false` correcto; 626,83 kB iniciales, con avisos de presupuesto/CommonJS existentes. |
| Edge integrado | **2 recorridos**, 1440×1000 y 390×844, con `scripts/check_manual_stories_ui.py`: frontend compilado, FastAPI/JWT reales, SQLite aislada y asset real. Sin errores JavaScript ni desbordamiento horizontal. |
| Regresión visual | **64 comprobaciones** con API controlada en `scripts/check_fundamental_stories_ui.py`. |
| Entorno configurado | Contacto público/compras devuelven `51938304590`; API institucional y JPEG de fachada HTTP 200 mediante aplicación real/TestClient. |

Los recorridos integrados incluyen teléfono, galería, contacto codificado,
asistencia persistida, bandejas por rol, receta/boleta PDF y encuesta única.
No envían mensajes externos ni acreditan una espera real de 2/24 horas; los
límites de tiempo se comprueban con reloj controlado.

## Cierres E33 — 23/11/2026

HU-002 y HU-004 pasan de Parcial a Completada por aceptación manual del usuario
con correo real de Gmail, sumada a la cobertura automatizada histórica.

| Historia | Evidencia de aceptación |
| --- | --- |
| HU-002 | Código recibido en Gmail para cuenta con alias de prueba; código introducido, cuenta verificada e ingreso correcto, confirmados por el usuario. |
| HU-004 | Enlace recibido en Gmail; cambio de contraseña exitoso; enlace anterior rechazado al intentar reutilizarlo; contraseña anterior rechazada y nueva aceptada. Segunda recuperación desde incógnito: sesión normal previa perdió acceso a Mis mascotas; al iniciar con la última clave, los datos volvieron a cargar. |

La comprobación de sesiones fue manual y visual, mediante capturas y confirmación
del usuario; no se inspeccionó la respuesta HTTP. El rechazo del enlace se observó
sin distinguir uso previo de caducidad; uso único y revocación cuentan además con
cobertura automatizada histórica. No se archivaron capturas ni secretos.

Se agregó «¿Olvidaste tu contraseña?» al diálogo de inicio de sesión.
`npm run build` correcto: 625,71 kB iniciales, avisos de presupuesto/CommonJS.
El diagnóstico `scripts/check_communications.py --check-smtp` confirmó conexión
y autenticación correctas con Gmail sin enviar mensajes. La recepción posterior
fue comprobada por el usuario en los recorridos reales de registro y recuperación.
No se reejecutaron la suite backend ni las integraciones PostgreSQL en E33.

Primera entrega restante: **3 parciales (HU-036, HU-039 y HU-050)**.
Segunda etapa: **16 parciales**. En total restan **18 historias de WhatsApp
y HU-018 (fotografías reales)**.

## Matriz de cierre E34 (histórica; alcance vigente en E35)

### Avance HU-018 — 23/11/2026

El usuario aportó una fotografía real de la fachada mediante imagen y URL de
Google. Se conservó como `assets/instalaciones/fachada-san-martin-de-porres.jpg`
y se publicó en la política institucional del entorno activo con el título
«Fachada y entrada de la Clínica Veterinaria San Martín de Porres».
La fotografía se sirve localmente desde `/uploads/instalaciones/`, sin depender
de Google en cada visita. Procedencia y comando de publicación para otros entornos
en `assets/instalaciones/README.md`.

Verificación: API pública y JPEG HTTP 200; imagen 1020×1020. Dos recorridos Edge
contra frontend/API reales (1440×1000 y 390×844): imagen cargada, título y texto
alternativo correctos, imagen completa sin recorte, sin desbordamiento horizontal
ni errores JavaScript. `npm run build` correcto (625,71 kB; avisos existentes).
Capturas de verificación guardadas en la carpeta temporal de trabajo, no en Git.
El conteo se conserva en 96/19/0 hasta la confirmación visual final del usuario
de la galería publicada; no se exige un número adicional de fotografías.

Actualización de galería: se incorporaron las nueve fotografías reales aportadas en
`frontend/public`, con copias JPEG optimizadas en `assets/instalaciones` (9439 KB
a 1352 KB). El entorno activo publica diez fotografías contando la fachada.
Presentación adaptable en columnas sin recortar las fotos, títulos descriptivos y
visor ampliado con navegación, cierre por Escape y retorno del foco. Comprobado en
Edge contra frontend/API reales en 1440×1000 y 390×844: diez imágenes cargadas,
sin desbordamiento horizontal ni errores JavaScript; navegación y cierre correctos.
Compilación correcta, con los avisos existentes de presupuesto y CommonJS.
HU-018 conserva su estado hasta la confirmación visual final del usuario.

| Historia | Funcionalidad disponible E34 | Aceptación real aún pendiente |
| --- | --- | --- |
| HU-018 | Subida, orden y publicación de galería; fachada real aportada por el usuario ya publicada y verificada en escritorio/móvil | Confirmación visual final del usuario de la fotografía en la galería pública. |
| HU-032 | Recordatorio en bandeja manual, worker o interfaz | Enviar y recibir el aviso real antes de la cita. |
| HU-036 | Cancelación con motivo y aviso manual privado | Cancelar, enviar y confirmar recepción por el cliente. |
| HU-039 | Referencia versionada y registro por administración, con persistencia y auditoría | Recibir un mensaje real del propietario y registrar su referencia. |
| HU-050 | Receta PDF con código de orden, desde bandeja autorizada | Adjuntar y recibir el PDF real con código correcto. |
| HU-056 | Próxima vacuna con fecha, política y contacto revalidados | Recibir recordatorio real con y sin cita, sin duplicados. |
| HU-066 | Código e importe en bandeja de caja | Recibir datos reales sin efectos financieros por abrir el aviso. |
| HU-067 | Leyenda y carga/revisión/validación del archivo recibido manualmente | Enviar un archivo real y registrarlo/validarlo una sola vez. |
| HU-097 | Tramos 24 h/2 h y rechazo de mensajes obsoletos | Recibir ambos tramos y comprobar invalidación al cambiar la cita. |
| HU-098 | Avisos con horario, estado y último cambio revalidados | Recibir los tres avisos reales sin mensajes obsoletos. |
| HU-099 | Bienvenida manual única tras verificar registro | Verificar con correo operativo y recibir la bienvenida real. |
| HU-100 | Seguimiento 2–48 h, invalidado por pago/comprobante/vencimiento | Recibir el aviso real y comprobar que no se prepara uno obsoleto. |
| HU-101 | Confirmación y boleta en caja, incluida venta directa y aprobación web | Recibir confirmación y PDF reales después del pago total. |
| HU-103 | Vacuna con contacto/plazo actual y espera recuperable | Recibir avisos reales con y sin cita y destinatario correcto. |
| HU-104 | Textos manuales personalizables y vista previa privada | Aceptar el texto personalizado mediante un envío real del alcance manual. |
| HU-105 | Aviso con contacto/asignación/último evento vigentes | Recibir aviso real tras aceptar reprogramación, sin duplicados. |
| HU-106 | Cancelación al profesional con motivo y estado vigente | Recibir avisos reales desde ambos orígenes de cancelación. |
| HU-107 | Aviso sin resultados; caso propio o derivación aceptada | Recibir aviso y acceder como propietario desde un frontend accesible. |
| HU-108 | Encuesta privada única, también sin cita, preparada en bandeja | Recibir enlace accesible, responder y comprobar uso único. |

Los criterios originales de despacho/recepción automáticos y plantillas aprobadas
no se acreditan con esta alternativa manual. El Word conserva el criterio anterior
junto al vigente E34; no hay cierre por asociación.

## Configuración y bloqueos documentados en E34 (histórico)

E34 usa **manual**, con el teléfono actualizado. Cada aviso lo envía una persona
y los archivos recibidos se registran en caja. `FRONTEND_URL` debe ser accesible
desde el dispositivo que abra laboratorio/encuesta; `localhost` sirve solo en el equipo local.

El diagnóstico local sigue sin `SMTP_HOST`/`MAIL_FROM`: la aceptación Gmail E33
es histórica y repetir registro/recuperación exige restaurar su configuración.
Docker Desktop no está disponible; se omiten las 24 integraciones PostgreSQL.

### Antecedentes de proveedores E33

El diagnóstico E33 confirmó SMTP preparado y autenticado con Gmail.
Siguen faltando las variables de WhatsApp/webhook:

- `WHATSAPP_PHONE_NUMBER_ID` y `WHATSAPP_ACCESS_TOKEN`.
- `WHATSAPP_APP_SECRET` y `WHATSAPP_VERIFY_TOKEN`.

En la revisión anterior Docker no respondía: el motor `dockerDesktopLinuxEngine` no estaba disponible.
Esto impide ejecutar en esta revisión las 24 pruebas nativas de PostgreSQL.
No demuestra un fallo del código de esas historias.

## Verificación local anterior a E33 (histórica)

| Comando y directorio | Resultado |
| --- | --- |
| `backend`: `.\.venv\Scripts\python.exe -m pytest -q` | 392 aprobadas, 24 omitidas, cero fallos; 107,23 s. Aviso de deprecación de Starlette/AnyIO. |
| `frontend`: `npm run build` | Correcto. Paquete inicial de 625,38 kB; avisos de presupuesto de 500 kB y dependencias CommonJS. |
| `backend`: `.\.venv\Scripts\python.exe scripts/check_communications.py` | No preparado: faltan las seis variables indicadas. No se enviaron mensajes. |
| Raíz: `docker info --format '{{.ServerVersion}}'` | No disponible; motor Docker inactivo. |

Las 416 pruebas aprobadas de E32 son evidencia histórica. La revisión local anterior obtuvo
es 392 aprobadas y 24 omitidas; no se presenta como una nueva ejecución completa
de PostgreSQL. En E33 sí se realizaron los recorridos manuales de correo descritos arriba.

## Secuencia para completar el cierre manual

1. Reiniciar API/frontend con `WHATSAPP_PROVIDER=manual` y comprobar el teléfono
   **938304590** en Configuración. La fachada real ya fue publicada.
2. Abrir **WhatsApp manual** en el panel del rol correspondiente. Los avisos
   programados se actualizan con worker o **Preparar avisos programados ahora**
   desde administración. Preparar y enviar cada mensaje con WhatsApp normal.
3. Para HU-039, el cliente envía el mensaje con referencia. Administración filtra
   la cita de hoy/mañana o pulsa **Limpiar** y usa **Registrar asistencia recibida**.
   Para HU-067, caja registra el archivo recibido y después valida el pago.
4. Ejecutar la matriz con destinatarios de prueba y registrar fecha, escenario,
   resultado y confirmación del receptor. `gestionado_manual` es una declaración
   del operador; no acredita por sí solo recepción ni automatización.
5. Confirmar visualmente la galería y configurar frontend/API accesibles para
   los enlaces. Restaurar SMTP local antes de repetir registro/recuperación.
6. Para las pruebas PostgreSQL, iniciar Docker Desktop y ejecutar desde la raíz:
   `.\backend\.venv\Scripts\python.exe backend/scripts/test_postgres.py --all`.
7. Actualizar el informe maestro únicamente para las historias cuyos criterios
   hayan sido acreditados. Conservar como Parcial cualquier cierre sin evidencia.

No incluir contraseñas, tokens, códigos de acceso ni documentos privados en la
evidencia. Los datos del proveedor se configuran localmente en `.env`.
