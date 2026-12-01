# Nueve historias de WhatsApp: cierre de aceptación — E36

Historias solicitadas: **HU-032, HU-036, HU-039, HU-097, HU-098, HU-099,
HU-104, HU-105 y HU-106**. Alcance vigente: botones con envío humano.

La mejora posterior de navegación y mensajes listos al abrir está documentada en
[MEJORA_MODALES_WHATSAPP_2026-11-30.md](MEJORA_MODALES_WHATSAPP_2026-11-30.md).

## Preparación realizada en la aplicación

El usuario autorizó usar **938 304 590** tanto para el cliente de prueba como
para el único veterinario existente. Se registró ese teléfono en el profesional
**#6, Veterinario de prueba**, sin crear otro veterinario.

Se creó el **cliente #11**, identificado como `Cliente PRUEBA WhatsApp N9-20261128`,
con una mascota de prueba y cinco citas. Las operaciones se realizaron mediante
la API en ejecución, con JWT, permisos y sede reales. Las cuentas y citas están
identificadas como pruebas; no se registraron atenciones, pagos ni ventas.

Estado comprobado el **28/11/2026 a las 10:04, hora de Perú**:

| Caso | Cita | Horario de Perú | Estado observado |
| --- | --- | --- | --- |
| Recordatorio de 2 h / asistencia | #27 | 28/11, 11:00 | Confirmada; asistencia aún sin registrar. |
| Recordatorio de 24 h / confirmación | #28 | 28/11, 13:00 | Confirmada; aviso dentro del tramo de más de 2 y hasta 24 h. |
| Reprogramación aceptada | #29 | 28/11, 15:30 | Reprogramada mediante propuesta veterinaria y aceptación del cliente de prueba. |
| Cancelación desde cliente | #30 | 28/11, 16:00 | Cancelada con motivo; repetir la cancelación conservó un solo aviso por destinatario. |
| Cancelación desde administración | #31 | 28/11, 16:30 | Cancelada con motivo y avisos al cliente/profesional. |

Los horarios y recordatorios conservan sus ventanas reales. Un aviso preparado
puede dejar de estar vigente al pasar la cita o cambiar su estado.

## Avisos concretos para la prueba de recepción

Ingresar como administrador en
[WhatsApp manual](http://localhost:4200/admin/comunicaciones).
Cada **Abrir WhatsApp #id** vuelve a validar el aviso; el envío se completa en el chat.

| Historia | Evidencia funcional comprobada | Aviso / acción de aceptación que resta |
| --- | --- | --- |
| HU-032 | Recordatorio con mascota, fecha y referencia completa. El usuario mostró el aviso de 2 h **#25** preparado, cita #28, y confirmó su recepción por WhatsApp. | **Aceptada — 28/11/2026**, aviso **#25**. |
| HU-036 | Cancelación con motivo desde el cliente, persistida e idempotente. Aviso #20 preparado con motivo/contacto comprobados; el usuario confirmó **«SI LLEGO»**. | **Aceptada — 28/11/2026**, aviso **#20**, cita #30. |
| HU-039 | Respuesta y registro confirmados por el usuario. **#36: asistencia a las 10:33:32 del 30/11**, un evento del administrador #1 y una notificación al veterinario #6. Reintento idempotente; fecha coincidente en API y Edge reales de las tres agendas. | **Aceptada — 30/11/2026**. |
| HU-097 | **Tramo de 2 h #25 recibido** y regresiones de invalidación aprobadas. **Tramo de 24 h #50 recibido** según «listo» al consultar su llegada; gestión manual auditada a las **09:38:35**, dentro de su ventana, sin llegada ni atención. | **Aceptada — 30/11/2026**, ambos tramos. |
| HU-098 | **Confirmación #39, cancelación #20 y reprogramación #40 recibidas**. El usuario confirmó ambos avisos #40/#41 con el horario efectivo del 30/11 a las 13:00; gestión manual corroborada por HTTP/BD. | **Aceptada — 30/11/2026**. |
| HU-099 | Alta administrativa del cliente #11 con una sola bienvenida #11, independiente de SMTP; acceso real en escritorio/móvil. Captura de gestión manual y recepción confirmada por el usuario. | **Aceptada — 28/11/2026**, aviso **#11**. |
| HU-104 | Texto de bienvenida guardado y aplicado al aviso pendiente #11; la bienvenida histórica gestionada #6 conservó su contenido, comprobado por SHA-256 antes/después. El usuario comprobó el texto preparado y confirmó su recepción. | **Aceptada — 28/11/2026**, aviso **#11**. |
| HU-105 | Propuesta aceptada en **#36**, horario **30/11 a las 13:00**. Ningún aviso por propuesta sola; un aviso al profesional **#41** tras aceptar, comprobado en Edge y recibido según confirmación expresa del usuario. | **Aceptada — 30/11/2026**, aviso **#41**. |
| HU-106 | Avisos únicos al profesional por ambos orígenes. El usuario confirmó **«SI LLEGO»** para **#21** (cliente, cita #30) y **«SI ESTA»** para **#24** (administración, cita #31). Motivos y teléfono autorizados comprobados. | **Aceptada — 28/11/2026**, avisos **#21/#24**. |

Accesos contextuales:

- [Consultar la asistencia registrada de la cita #36 en Citas](http://localhost:4200/admin/citas).
- [Recordatorio #50 gestionado de la cita #36 (consultar Gestionados manualmente)](http://localhost:4200/admin/comunicaciones?tipo=cita&referencia=36&evento=recordatorio_24h).
- [Cancelación al veterinario #24 aceptada, cita #31](http://localhost:4200/admin/comunicaciones?tipo=cita&referencia=31&evento=veterinario_cancelacion).
- [Bienvenida personalizada #11](http://localhost:4200/admin/comunicaciones?tipo=cliente&referencia=11&evento=bienvenida).
- [Cita #27: recordatorio de 2 h](http://localhost:4200/admin/comunicaciones?tipo=cita&referencia=27).
- [Cita #28: confirmación y recordatorio de 24 h](http://localhost:4200/admin/comunicaciones?tipo=cita&referencia=28).
- [Cita #29: reprogramación de cliente y veterinario](http://localhost:4200/admin/comunicaciones?tipo=cita&referencia=29).
- [Cita #30: cancelación desde cliente](http://localhost:4200/admin/comunicaciones?tipo=cita&referencia=30).
- [Cita #31: cancelación administrativa](http://localhost:4200/admin/comunicaciones?tipo=cita&referencia=31).

Después del envío se puede registrar la gestión manual. La aceptación se anota
cuando el usuario confirme el contenido recibido; para HU-039, también la respuesta
recibida y su registro administrativo. Al terminar la preparación inicial todos
los mensajes estaban pendientes de envío y las asistencias no se declararon recibidas.

## Aceptación guiada de bienvenida — 28/11/2026

- Captura del **mensaje preparado #11**: teléfono de prueba y nombre del cliente
  sustituidos en el texto personalizado guardado.
- Captura de **Gestionados manualmente**: aviso **#11**, cliente **#11**, en
  `gestionado_manual`; el aviso histórico **#6** corresponde al cliente **#10**.
- Al preguntar si la bienvenida llegó completa con el texto personalizado,
  el usuario confirmó **«si llego»**. La recepción se registra por su confirmación;
  el estado manual de la aplicación no verifica entrega por sí mismo.
- **HU-099 y HU-104 aceptadas** en el alcance manual vigente. En ese punto quedaban por comprobar
  HU-032, HU-036, HU-039, HU-097, HU-098, HU-105 y HU-106.

## Recorrido guiado de recordatorio — 28/11/2026

El usuario mostró el **mensaje preparado #25**, recordatorio de **2 h** de la
**cita #28**, con cliente, mascota, fecha **28/11/2026 13:00** y referencia completa
de asistencia. Después de indicarle que lo enviara por WhatsApp, confirmó
**«si llego»**: **HU-032 aceptada** y recepción del **tramo de 2 h de HU-097
comprobada**. La última captura de la aplicación era de preparación; la recepción
se acredita por la confirmación posterior del usuario, sin afirmar un nuevo
estado de gestión no observado.

La respuesta de asistencia no se confirmó durante este tramo. Se intentó continuar
HU-039 con la cita #28, pero la captura posterior mostró su estado No asistió;
se prepararon las continuidades #33/#34, que después recibieron atención. La referencia
privada se conserva en el mensaje de la aplicación y no se copia aquí.

El aviso **#15** documenta la preparación inicial del tramo de 24 h de la cita
#28. Al estar esta cita en el tramo de 2 h, para aceptar HU-097 se necesita
comprobar también un envío de 24 h con una cita dentro de esa otra ventana.

## Continuidad tras caducar las citas — 28/11/2026, 22:45 (Perú)

La captura del usuario mostró que las citas de las 11:00, 13:00 y 15:30 ya
figuraban como **No asistió**. Se corroboró por HTTP/BD: **#27/#28/#29 no_asistio**,
**#30/#31 cancelada**. El botón de asistencia requiere una cita confirmada o
reprogramada, futura y de hoy o mañana; por eso no estaba disponible para #28.

La disponibilidad real no ofrece franjas para el 29/11. Se reservó por API la
primera franja siguiente para el mismo cliente #11, mascota #7 y veterinario #6:

| Dato | Estado comprobado |
| --- | --- |
| Cita de continuidad | **#33**, identificada como prueba N9 de HU-039/HU-097. |
| Horario | **30/11/2026, 10:00, Perú**. |
| Estado | **Confirmada**, asistencia aún sin registrar. |
| Confirmación al cliente | **Aviso #34**, preparado al teléfono autorizado; recepción pendiente. |
| Registro de asistencia HU-039 | Se habilita el **29/11/2026 a las 00:00**. Obtener y responder su referencia vigente entonces. |
| Recordatorio de 24 h HU-097 | Su ventana comienza el **29/11/2026 a las 10:00**; todavía no se generó ese aviso. |

Verificación real en Edge: cita #33 confirmada al filtrar **Desde/Hasta 30/11**,
sin botón de asistencia el 28/11 por estar fuera de su ventana; aviso #34 preparado
con fecha **30/11/2026 10:00** y enlace al contacto autorizado. Sin errores JavaScript.
Capturas en la carpeta temporal de trabajo. Recepción y respuesta siguen pendientes.

### Sustitución del aviso cancelado — 28/11/2026, 23:03 (Perú)

El usuario mostró el error de preparación del **aviso #34**, mientras su lista
anterior aún lo mostraba pendiente. Se comprobó por HTTP/BD su estado **cancelado**
y el motivo: la cita **#33** tiene el **proceso #6 en atención**, iniciado a las
**22:50**. El rechazo corresponde a la validación que impide preparar avisos
previos una vez iniciada la atención.

Se preparó otra operación de prueba disponible: **cita #34**, mismo cliente,
mascota y veterinario, **confirmada para el 30/11/2026 a las 10:30**, sin llegada,
atención ni asistencia registrada. Su **confirmación es el aviso #35**, preparado
al contacto autorizado y comprobado en Edge real con la fecha correcta, sin errores
JavaScript. La recuperación excluye citas con llegada o atención para no reutilizar
ese tipo de operación en el recorrido previo a la consulta.

**Plan en ese momento:** respuesta de asistencia de **#34** desde el **29/11 a las
00:00**; recordatorio de 24 h desde el **29/11 a las 10:30**. Ambos siguen pendientes
de prueba real. No se realizó envío externo durante esta preparación; la recepción
de la confirmación **#35** queda pendiente de comprobación del usuario.

### Segundo rechazo y corrección de la bandeja — 28/11/2026

El usuario informó **«NADA»** y mostró el aviso #35 aún como pendiente junto a los
nuevos avisos de receta #37 y orden #36. HTTP/BD corroboraron **#34 Atendida** y
su **proceso #7 cerrado a las 23:09**. Por eso la confirmación #35 quedó cancelada;
no se acreditó su recepción. La lista anterior seguía mostrando botones de envío.

Corrección aplicada:

- Al preparar de nuevo un aviso cancelado, la API incluye el identificador y su
  motivo guardado; distingue también la gestión manual ya registrada.
- Después de un HTTP 409 al preparar/abrir o gestionar, la bandeja se consulta
  nuevamente, conserva el motivo y retira el texto y las acciones desactualizadas.
- **87 pruebas backend aprobadas**, incluidas cuatro regresiones nuevas para
  preparación/gestión después de iniciar o cerrar la atención.
- **Compilación Angular correcta** y **dos recorridos Edge aprobados**, escritorio
  1440×1000 y móvil 390×844, con API/JWT y SQLite aislada. Incluyen la cancelación
  concurrente al abrir WhatsApp y al registrar gestión, cierre de ventana en error,
  limpieza de pendientes y consulta posterior del motivo en Avisos cancelados.
- Verificación adicional contra la aplicación operativa: #35 se muestra cancelado
  sin acciones y la **cancelación #20, cita #30**, se prepara con motivo y contacto
  autorizado, sin errores JavaScript. Ese es el siguiente envío del usuario.

Las citas #33/#34 ya no son candidatas para HU-039, el tramo de 24 h de HU-097 o
una reprogramación previa a la atención. Estas comprobaciones continúan pendientes
de una cita elegible. Conteo de aceptación conservado: **99/16/0**.

## Aceptación de cancelación al cliente — 28/11/2026

Tras la preparación correcta por HTTP/Edge del **aviso #20**, cita **#30**, con
motivo y contacto autorizados, se indicó al usuario abrir WhatsApp y enviarlo.
El usuario confirmó **«SI LLEGO»**. **HU-036 aceptada** en el alcance manual.
La recepción se documenta por su confirmación, sin atribuir un estado de gestión
de la aplicación que no se haya mostrado.

En **HU-098** queda comprobado el aviso de cancelación; la historia continúa
Parcial hasta comprobar también confirmación y reprogramación vigentes.

Para **HU-106**, los avisos **#21** (cancelación desde cliente) y **#24**
(cancelación desde administración), dirigidos al veterinario #6, se revalidaron
por HTTP a las **23:33**: ambos devuelven preparación correcta, con motivo y
contacto autorizados. En ese momento todavía no se había confirmado su recepción.

### Avance de cancelación al veterinario — HU-106

Después de recuperar el acceso al sistema, se preguntó expresamente por el
**aviso #21** y el usuario confirmó **«SI LLEGO»**: recepción del origen cliente
comprobada. El **aviso #24**, cita #31, volvió a prepararse por HTTP a las
**23:47**, con motivo y contacto autorizados. Después del envío guiado se consultó
su recepción y el usuario confirmó **«SI ESTA»**: origen administración recibido.
**HU-106 aceptada** con ambos orígenes comprobados. Conteo actualizado: **101/14/0**.

## Continuidad de las cuatro historias restantes — 28/11/2026, 23:55

Se reservó la primera franja disponible siguiente con el mismo cliente #11,
mascota #7 y veterinario #6: **cita #35, confirmada para el 30/11/2026 a las 11:00
(Perú)**, sin llegada, asistencia ni atención. Su motivo identifica expresamente
la prueba de mensajes de HU-039/097/098/105 y el requisito de mantenerla sin iniciar.

Su **confirmación es el aviso #39**, preparado por HTTP y comprobado en Edge real
con la fecha y el contacto autorizados. La recepción queda pendiente del usuario.
El recorrido continúa desde **Administrador → WhatsApp manual**: recibir y gestionar
#39 antes de proponer/aceptar el nuevo horario para HU-098/HU-105.

Con el horario inicial, la asistencia de #35 se habilita el **29/11 a las 00:00**,
y la ventana del recordatorio de 24 h comienza a las **11:00** de ese día. Una
reprogramación posterior cambia sus referencias y ventanas; se usarán las vigentes
en cada paso. No se enviaron mensajes ni se declaró asistencia en esta preparación.

## Confirmación recibida y propuesta aceptada — 29/11/2026, 00:05

El usuario indicó **«LISTO TODO OKEY»** tras enviar y gestionar la confirmación
**#39**. A las **00:01** se corroboró su estado `gestionado_manual` y la cita
**#35 confirmada**, sin llegada ni atención. En HU-098 quedan así recibidas la
confirmación #39 y la cancelación #20.

El flujo de propuesta veterinaria se ejecuta sobre una solicitud aún pendiente.
Se creó la reserva de prueba **#36**, mismo cliente #11, mascota #7 y profesional
#6, inicialmente para el **30/11 a las 11:30**. El veterinario propuso las
**13:00** y el propietario aceptó mediante sus endpoints y roles reales:

- Tras la propuesta sola: **0 avisos de reprogramación**.
- Tras aceptar: **#36 reprogramada al 30/11/2026 a las 13:00**, sin atención ni llegada.
- **#40 al cliente** y **#41 al veterinario**, un solo aviso de cada tipo, preparados
  con fecha/contacto autorizados. Ambos comprobados en Edge real; el profesional
  accede al suyo desde su propia bandeja. Sin errores JavaScript ni envío externo.
- La cita #35 y el contenido histórico gestionado de #39 se conservaron; este
  último se contrastó por SHA-256 antes y después.

Pendientes: recepción de **#40 para cerrar HU-098** y de **#41 para cerrar HU-105**.
La asistencia y el recordatorio de 24 h mantienen sus pruebas independientes.
Conteos sin cambios: **101 completadas, 14 parciales, 0 pendientes**.

## Recepción de reprogramaciones y últimas dos historias — 30/11/2026

El usuario no encontraba #41 en pendientes. HTTP/BD corroboraron a las **09:20**
que **#40 y #41 ya estaban en `gestionado_manual`**, visibles con ese filtro tanto
en administración como, para #41, en veterinaria. Se consultó expresamente si ambos
llegaron por WhatsApp con el horario **30/11/2026 13:00** y respondió **«si llegron»**.
**HU-098 y HU-105 aceptadas**; recepción acreditada por su confirmación, junto a
las comprobaciones de preparación, contacto y ausencia de duplicados anteriores.

La consulta operativa posterior mostró **#35 Atendida**, sin asistencia registrada,
y **#36 Reprogramada para hoy a las 13:00**, sin llegada, atención ni asistencia.
Su **recordatorio de 24 h #50** está pendiente. A las **09:27** se preparó y comprobó
por HTTP/Edge con unas **3,5 horas restantes**, dentro de la ventana de más de 2 y
hasta 24 h, y con teléfono autorizado. La referencia completa coincide con el portal
del propietario; su código privado no se copia en esta documentación.

También se comprobó el botón **Registrar asistencia recibida #36** en Citas. El
recorrido restante es recibir #50 **antes de las 11:00** mientras siga en su ventana,
responder con su referencia completa y registrar la respuesta real en #36.
**En ese momento HU-097 y HU-039 seguían parciales** hasta esas comprobaciones.

### Recordatorio recibido y última historia — 30/11/2026, 09:40

El usuario mostró inicialmente la preparación del aviso financiero #36, distinto
de la cita #36. Se aclaró que el recordatorio correcto era **#50** y se revalidó su
preparación por HTTP a las **09:36**. Después de indicarle que enviara ese aviso y
confirmara su llegada, respondió **«listo»**. Se registra como su confirmación de
recepción del recordatorio correcto.

HTTP/BD corroboraron **#50 gestionado_manual** y una única auditoría de gestión
por el administrador #1 a las **09:38:35**, dentro de la ventana de más de 2 h de
la cita de las 13:00. Junto con la recepción previa del tramo de 2 h #25 y las
regresiones E36, queda **HU-097 aceptada**.

A las **09:40** la **cita #36** seguía reprogramada a las 13:00, sin llegada,
atención ni asistencia confirmada. **En ese punto solo restaba HU-039**: el propietario envía
la referencia completa **ASISTIRE 36** con su código vigente, y administración
registra el mensaje real recibido. Preparar el aviso y gestionar su envío no
registran esa asistencia.

### Corrección de apertura del formulario de asistencia — 30/11/2026

Tras el reporte **«nada no funciona»**, a las **09:58** se corroboró que #36 seguía
reprogramada a las 13:00, sin llegada ni atención ni asistencia. El portal devolvía
su referencia y esta coincidía con la del recordatorio #50.

Se reprodujo en Edge que al pulsar el botón el formulario quedaba **a 1924 píxeles
del borde superior en una ventana de 1000 píxeles**, fuera de vista, sin foco en el
teléfono. Se corrigió su apertura para desplazarse al formulario después del render
y enfocar ese campo, con margen para la cabecera.

Verificación:

- **Compilación Angular correcta** y **dos recorridos Edge aprobados**, escritorio
  1440×1000 y móvil 390×844, con API/JWT reales sobre SQLite aislada. Antes de rellenar
  se comprueban título y teléfono en pantalla y foco; después se registra la
  asistencia del dato aislado y se comprueba su persistencia y consulta.
- Comprobación adicional en la aplicación operativa: formulario entero entre
  **558 y 968 píxeles**, teléfono enfocado, referencia #50 coincidente con el portal,
  botón habilitado con teléfono y referencia completos, sin errores JavaScript.
- El diagnóstico operativo rellenó el formulario sin enviarlo; a las **10:10** la
  asistencia real de #36 seguía sin registrar. La respuesta de WhatsApp y su registro
  por el usuario seguían pendientes en ese momento; **HU-039 conservaba Parcial y el conteo 104/11/0**.

La referencia completa se facilita privadamente al usuario para evitar errores de
copia y no se incorpora a los documentos del repositorio.

## Cierre final de las nueve historias — 30/11/2026, 10:46

El usuario confirmó **«LISTO SE ENVIO»** para la respuesta y después **«YA SE
REGISTRO OSEA TODO CONFORME LISTO»**. Se corroboró la asistencia de la **cita #36**,
registrada a las **10:33:32 (Perú)**, con validación del contacto y referencia vigentes.

La verificación final contra la aplicación operativa comprobó:

- **Un solo evento de asistencia**, #34, autor administrador #1, y **una sola
  notificación**, #60, dirigida al veterinario #6.
- Al repetir la petición con la misma referencia se conserva la fecha original,
  sin duplicar el evento ni la notificación.
- Las consultas HTTP con roles **Cliente, Administrador y Veterinario** devuelven
  la misma fecha de asistencia de #36.
- **Tres vistas Edge reales**, una por rol, muestran «Asistencia confirmada por
  WhatsApp» en la cita correcta; sin errores JavaScript. Las vistas de cliente y
  administración retiran las acciones para registrar de nuevo esa confirmación.
- La cita conserva su estado **Reprogramada** y horario de las 13:00; confirmar
  asistencia no registra llegada ni atención clínica.

**HU-039 aceptada**. Quedan aceptadas las nueve solicitadas: **HU-032, HU-036,
HU-039, HU-097, HU-098, HU-099, HU-104, HU-105 y HU-106**, en el alcance acordado
de WhatsApp por botones y envío humano. Las capturas y el resumen de la verificación
operativa se guardaron en la carpeta temporal de trabajo, sin incorporar códigos
privados ni credenciales al repositorio.

## Corrección realizada durante estos recorridos

La consulta de disponibilidad generaba consultas a la base remota por cada franja
horaria. Se cargan ahora una sola vez los horarios, bloqueos, citas y política,
con **un máximo de cinco SELECT** en la regresión agregada. Se conservan los
descansos, excepciones, citas activas, profesionales activos y límites de intervalo.
La reserva mantiene su validación transaccional de conflictos.

## Verificación técnica E36

- `backend/scripts/test_postgres.py --all --port 55433`: **594 aprobadas,
  0 omitidas, 0 fallos**, 169,82 s, PostgreSQL 15 temporal; migraciones hasta
  `20261124_27`. Eliminación del contenedor y la red comprobada al terminar.
- Un caso nuevo en `tests/test_clinic_hours_stories.py`: un solo profesional,
  bloqueo que comienza el día anterior, cita cancelada, descansos, límites de
  intervalos y máximo de cinco SELECT para consultar el día completo.
- **Tres recorridos Edge contra HTTP real**, sin sustituir respuestas por
  TestClient: administración en 1440×1000 y 390×844; veterinaria en 1440×1000.
  Bienvenida personalizada, enlace al teléfono autorizado, recordatorio con
  referencia y aviso de reprogramación accesible al profesional. Sin errores
  JavaScript ni desbordamiento horizontal.
- Las capturas y el resumen operativo se guardaron en la carpeta temporal de
  trabajo. No se incluyen JWT, contraseñas ni referencias privadas de asistencia
  en esta documentación.

**Estado de aceptación del grupo:** **9 de 9 aceptadas**. Su cierre local dejó el
informe en 105 completadas y 10 parciales; la consolidación posterior con `f5f3ffb`
incorpora los otros diez cierres y deja **115 completadas, 0 parciales y 0 pendientes**.
Detalle en [la consolidación E36](CONSOLIDACION_CIERRES_2026-11-30.md). Este grupo mantiene las nueve aceptadas,
incluidas respuesta real y asistencia registrada. Las verificaciones técnicas anteriores no
realizaron envíos externos; la bienvenida, el recordatorio y las cancelaciones al
cliente y al veterinario fueron enviados por el usuario durante el recorrido guiado.
