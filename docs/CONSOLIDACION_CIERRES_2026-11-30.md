# Consolidación de cierres e integración de cambios — 30/11/2026

**Estado consolidado del informe: 115 completadas, 0 parciales y 0 pendientes.**
Se unen dos avances complementarios sobre la base de 96 completadas de E35:

- **Cierres locales, `6a14191`:** HU-032, HU-036, HU-039, HU-097, HU-098, HU-099,
  HU-104, HU-105 y HU-106. Sus recepciones y la asistencia de #36 se contrastaron
  en el recorrido guiado de [la matriz E36](CIERRE_NUEVE_WHATSAPP_2026-11-28.md).
- **Cierres remotos, `f5f3ffb`:** HU-018, HU-050, HU-056, HU-066, HU-067, HU-100,
  HU-101, HU-103, HU-107 y HU-108. El commit documenta la aceptación del otro grupo
  y declara pendiente incorporar esos estados al Word. Esta integración los incorpora.

## Alcances de los cierres remotos

| Historia | Evidencia documentada en `f5f3ffb` y alcance aceptado |
| --- | --- |
| HU-018 | Aceptación visual de la galería de diez fotografías, incluida la fachada, el 28/11. |
| HU-050 | Receta de Chasca, atención #9, aviso #49, archivo enviado y abierto en chat propio. Unicidad de orden con cobertura técnica, sin nueva comprobación operativa en esa sesión. |
| HU-056 / HU-103 | Vacunas desde Nueva atención y con cita: registros #10/#11 y avisos #61/#63 gestionados. Preparación repetida sin duplicados; aviso #64 invalidado al cambiar fecha y #65 preparado con la fecha vigente. |
| HU-066 | Aviso #28 de orden por S/ 50 enviado al chat propio. Consulta posterior: orden pendiente, sin abonos ni venta en ese momento. |
| HU-067 | Archivo de prueba con leyenda, carga y validación en Caja y una venta asociada. Prueba complementaria por etapas: el envío de WhatsApp se realizó después de validar; no se documenta un nuevo recorrido completo previo a la carga. |
| HU-100 | Aviso #66 de seguimiento de una orden pendiente dentro de su ventana, enviado al chat propio y gestionado. Invalidación por pago cubierta técnicamente. |
| HU-101 | Confirmación #29 y boleta PDF enviados y abiertos en chat propio; gestión manual confirmada. Cierre del escenario de orden probado; venta directa y pedido web mantienen su cobertura técnica descrita. |
| HU-107 | Resultado ficticio de Chasca visible en el portal del propietario, aviso #67 enviado al chat propio y gestionado. Alcance local en esa computadora. |
| HU-108 | Encuesta #9 respondida y persistida, reapertura mostrando agradecimiento sin formulario. Rechazo 409 a segunda respuesta cubierto con datos aislados. La apertura local requirió retirar el punto final del enlace. |

Los alcances anteriores provienen del registro de aceptación del commit remoto.
La consolidación conserva esas precisiones y el historial en
[`backend/ESTADO_HISTORIAS.md`](../backend/ESTADO_HISTORIAS.md); no amplía el alcance
a recepción independiente, transporte automático ni acceso desde otro dispositivo.

## Integración funcional

- Se conservan los modales de WhatsApp/asistencia, el menú administrativo agrupado,
  la corrección del gráfico y la consulta de disponibilidad optimizada del trabajo local.
- Se incorporan la consulta de laboratorio del propietario, el registro de vacunas
  desde ficha, la edición de próxima fecha y la invalidación/recuperación de avisos remotos.
- El recorrido de interfaz reúne las pruebas de modales y conflictos locales con
  la visualización de laboratorio y aislamiento por propietario añadidos en remoto.

Los conteos anteriores de cada rama se mantienen como historia del avance. El estado
actual consolidado es el que figura al principio de este documento y en el Word.

## Comprobaciones de la integración

- **137 pruebas backend aprobadas**, sin omisiones, en botones, WhatsApp manual,
  cierre funcional, horarios, próxima fecha preventiva y vacunación desde ficha.
- **Compilación Angular correcta** con los componentes de ambas ramas.
- **Dos recorridos Edge aprobados**, 1440×1000 y 390×844, con API/JWT reales y
  SQLite aislada: modales, asistencia, PDF, conflictos de estado, laboratorio visible
  al propietario y ausencia del resultado para otra cuenta.
- Informe Word validado como ZIP/XML, con **115 filas y 115 estados Completada**;
  los cierres y alcances anteriores se conservan como evidencia histórica.
