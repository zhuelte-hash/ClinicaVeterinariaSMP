export type ManualContext = 'cita' | 'atencion' | 'orden' | 'venta' | 'cliente';
export interface ManualRow { id: number; evento: string; estado: string; destinatario: string; entidad_id: number | null; fecha: string; documento_disponible: boolean; error: string | null; }
export interface ManualInbox { modo: string; puede_gestionar: boolean; mensajes: ManualRow[]; alcance: string; }
export interface PreparedMessage { id: number; evento: string; destinatario: string; contenido: string; whatsapp_url: string; documento_disponible: boolean; instrucciones: string; }
export interface ManualInboxDialogData { tipo?: ManualContext; referencia?: number; evento?: string; }
export interface ManualInboxResult { changed?: boolean; }
export interface MessageDialogData { message: PreparedMessage; eventLabel: string; operationLabel: string; notice?: string; }
export interface MessageDialogResult { managed?: boolean; error?: string; }
export interface AttendanceDialogData { citaId?: number; }
export interface AttendanceDialogResult { registered: boolean; citaId: number; }
export interface AttendanceContext {
  cita_id: number; cliente_nombre: string; mascota_nombre: string; fecha_hora_programada: string;
  estado: string; telefono_contacto: string; asistencia_confirmada_en: string | null;
  puede_registrar: boolean; motivo: string | null; mensaje_solicitud: string | null; whatsapp_url: string | null;
}
