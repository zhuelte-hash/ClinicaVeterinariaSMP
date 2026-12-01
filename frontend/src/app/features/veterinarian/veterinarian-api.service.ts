import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { AppointmentStatus } from '../appointments/appointments.models';
export interface Referral { id: number; proceso_id: number; mascota_id: number; mascota: string; remitente_id: number; receptor_id: number; remitente: string; receptor: string; motivo: string; estado: string; respuesta: string | null; aceptada_en: string | null; fecha: string; }
import { ClinicService, Pet } from '../appointments/appointments.models';
import { AppointmentSummary, AttentionStatus, ClinicalRecord, CoordinationUpdate, Diagnosis, ExamOrder, ExamPriority, ExamStatus, Notification, Prescription, ScheduleBlock, VeterinarianAppointment, VeterinarianClient, VeterinarianClientPayload, VeterinarianClinicalRecord, VeterinarianPatient, VeterinarianSchedule } from './veterinarian.models';

@Injectable({ providedIn: 'root' })
export class VeterinarianApiService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = `${environment.apiUrl}/portal/veterinario`;
  referrals() { return this.http.get<Referral[]>(`${this.baseUrl}/derivaciones`); }
  specialists() { return this.http.get<{ id: number; nombre: string; especialidad: string | null }[]>(`${this.baseUrl}/especialistas`); }
  createReferral(process: number, receptor_id: number, motivo: string) { return this.http.post(`${this.baseUrl}/atenciones/${process}/derivaciones`, { receptor_id, motivo }); }
  answerReferral(id: number, aceptar: boolean, respuesta: string) { return this.http.post(`${this.baseUrl}/derivaciones/${id}/responder`, { aceptar, respuesta }); }

  getRequests(date?: string, status?: AppointmentStatus, search?: string, includeClosed = false, endDate?: string): Observable<VeterinarianAppointment[]> {
    const params: Record<string, string> = {};
    if (date) params[endDate ? 'fecha_inicial' : 'fecha'] = date;
    if (endDate) params['fecha_final'] = endDate;
    if (status) params['estado'] = status;
    if (search) params['busqueda'] = search;
    if (includeClosed) params['incluir_finalizadas'] = 'true';
    return this.http.get<VeterinarianAppointment[]>(`${this.baseUrl}/solicitudes`, { params });
  }

  updateRequest(id: number, data: CoordinationUpdate): Observable<VeterinarianAppointment> {
    return this.http.patch<VeterinarianAppointment>(`${this.baseUrl}/solicitudes/${id}`, data);
  }

  registerArrival(id: number): Observable<VeterinarianAppointment> {
    return this.http.post<VeterinarianAppointment>(`${this.baseUrl}/solicitudes/${id}/llegada`, {});
  }
  markNoShow(id: number, motivo: string): Observable<VeterinarianAppointment> { return this.http.post<VeterinarianAppointment>(`${this.baseUrl}/solicitudes/${id}/inasistencia`, { motivo }); }

  getClients(): Observable<VeterinarianClient[]> {
    return this.http.get<VeterinarianClient[]>(`${this.baseUrl}/clientes`);
  }
  getPetsForClient(clientId: number): Observable<Pet[]> { return this.http.get<Pet[]>(`${this.baseUrl}/clientes/${clientId}/mascotas`); }
  getPatients(): Observable<VeterinarianPatient[]> { return this.http.get<VeterinarianPatient[]>(`${this.baseUrl}/mascotas`); }
  getPatient(id: number): Observable<VeterinarianPatient> { return this.http.get<VeterinarianPatient>(`${this.baseUrl}/mascotas/${id}`); }
  getClinicalRecords(): Observable<VeterinarianClinicalRecord[]> { return this.http.get<VeterinarianClinicalRecord[]>(`${this.baseUrl}/atenciones`); }

  createClient(data: VeterinarianClientPayload): Observable<VeterinarianClient> {
    return this.http.post<VeterinarianClient>(`${this.baseUrl}/clientes`, data);
  }

  updateClient(id: number, data: VeterinarianClientPayload): Observable<VeterinarianClient> {
    return this.http.patch<VeterinarianClient>(`${this.baseUrl}/clientes/${id}`, data);
  }

  getSummary(): Observable<AppointmentSummary> { return this.http.get<AppointmentSummary>(`${this.baseUrl}/resumen`); }
  getSchedules(): Observable<VeterinarianSchedule[]> { return this.http.get<VeterinarianSchedule[]>(`${this.baseUrl}/horarios`); }
  createSchedule(data: { dia_semana: number; hora_inicio: string; hora_fin: string; activo: boolean }): Observable<VeterinarianSchedule> { return this.http.post<VeterinarianSchedule>(`${this.baseUrl}/horarios`, data); }
  updateSchedule(id: number, data: { dia_semana: number; hora_inicio: string; hora_fin: string; activo: boolean }): Observable<VeterinarianSchedule> { return this.http.patch<VeterinarianSchedule>(`${this.baseUrl}/horarios/${id}`, data); }
  getBlocks(): Observable<ScheduleBlock[]> { return this.http.get<ScheduleBlock[]>(`${this.baseUrl}/bloqueos`); }
  createBlock(data: { fecha_hora_inicio: string; fecha_hora_fin: string; motivo: string }): Observable<ScheduleBlock> { return this.http.post<ScheduleBlock>(`${this.baseUrl}/bloqueos`, data); }
  deleteBlock(id: number): Observable<void> { return this.http.delete<void>(`${this.baseUrl}/bloqueos/${id}`); }
  getPetHistory(id: number): Observable<ClinicalRecord[]> { return this.http.get<ClinicalRecord[]>(`${this.baseUrl}/mascotas/${id}/historial`); }
  uploadClinicalImage(processId: number, tipoExamen: string, fechaEstudio: string, file: File): Observable<{ id: number; tipo_examen: string; archivo_ruta: string; fecha_estudio: string }> {
    const body = new FormData(); body.append('archivo', file);
    return this.http.post<{ id: number; tipo_examen: string; archivo_ruta: string; fecha_estudio: string }>(`${this.baseUrl}/atenciones/${processId}/imagenes?tipo_examen=${encodeURIComponent(tipoExamen)}&fecha_estudio=${encodeURIComponent(fechaEstudio)}`, body);
  }
  createInitialHistory(id: number, data: Partial<ClinicalRecord>): Observable<ClinicalRecord> { return this.http.post<ClinicalRecord>(`${this.baseUrl}/mascotas/${id}/historial`, data); }
  registerAttention(id: number, data: Record<string, unknown>): Observable<ClinicalRecord> { return this.http.patch<ClinicalRecord>(`${this.baseUrl}/solicitudes/${id}/atencion`, data); }
  startAttention(id: number): Observable<ClinicalRecord> { return this.http.post<ClinicalRecord>(`${this.baseUrl}/solicitudes/${id}/atencion/iniciar`, {}); }
  updateAttentionStatus(processId: number, estado: AttentionStatus): Observable<ClinicalRecord> { return this.http.patch<ClinicalRecord>(`${this.baseUrl}/atenciones/${processId}/estado`, { estado }); }
  getPrivateNotes(processId: number): Observable<{ notas: string }> { return this.http.get<{ notas: string }>(`${this.baseUrl}/atenciones/${processId}/notas-privadas`); }
  savePrivateNotes(processId: number, notas: string): Observable<{ notas: string }> { return this.http.put<{ notas: string }>(`${this.baseUrl}/atenciones/${processId}/notas-privadas`, { notas }); }
  updateClinicalResults(processId: number, examenesResultados: string): Observable<ClinicalRecord> { return this.http.patch<ClinicalRecord>(`${this.baseUrl}/atenciones/${processId}/resultados`, { examenes_resultados: examenesResultados }); }
  addDiagnosis(processId: number, data: { descripcion: string; codigo?: string; es_principal?: boolean; observaciones?: string }): Observable<Diagnosis> { return this.http.post<Diagnosis>(`${this.baseUrl}/atenciones/${processId}/diagnosticos`, data); }
  addExamOrder(processId: number, data: { tipo: string; prioridad: ExamPriority }): Observable<ExamOrder> { return this.http.post<ExamOrder>(`${this.baseUrl}/atenciones/${processId}/ordenes-examen`, data); }
  getExamOrders(processId: number): Observable<ExamOrder[]> { return this.http.get<ExamOrder[]>(`${this.baseUrl}/atenciones/${processId}/ordenes-examen`); }
  updateExamOrder(orderId: number, data: { estado: ExamStatus; resultado?: string; interpretacion?: string }): Observable<ExamOrder> { return this.http.patch<ExamOrder>(`${this.baseUrl}/ordenes-examen/${orderId}`, data); }
  savePrescription(processId: number, data: { indicaciones_generales?: string; detalles: Omit<import('./veterinarian.models').PrescriptionDetail, 'id' | 'receta_id'>[] }): Observable<Prescription> { return this.http.put<Prescription>(`${this.baseUrl}/atenciones/${processId}/receta`, data); }
  addProcedure(processId: number, data: { nombre: string; medicamentos_materiales?: { nombre: string; cantidad?: string; unidad?: string }[]; observaciones?: string }): Observable<unknown> { return this.http.post(`${this.baseUrl}/atenciones/${processId}/procedimientos`, data); }
  registerRecordVaccine(processId: number): Observable<unknown> { return this.http.post(`${this.baseUrl}/atenciones/${processId}/vacuna-desde-ficha`, {}); }
  updatePreventiveNextDate(processId: number, applicationId: number, date: string | null): Observable<unknown> { return this.http.patch(`${this.baseUrl}/atenciones/${processId}/preventivos/${applicationId}/proxima-fecha`, { proxima_fecha: date }); }
  addPreventive(processId: number, data: { tipo: 'vacuna' | 'desparasitacion'; producto: string; lote?: string; fecha_vencimiento?: string; fecha_aplicacion?: string; proxima_fecha?: string; observaciones?: string }): Observable<unknown> { return this.http.post(`${this.baseUrl}/atenciones/${processId}/preventivos`, data); }
  getServices(): Observable<ClinicService[]> { return this.http.get<ClinicService[]>(`${this.baseUrl}/servicios`); }
  createPet(clientId: number, data: { nombre: string; especie: string; raza?: string; sexo?: string; fecha_nacimiento?: string; peso_actual?: string; caracteristicas?: string }): Observable<Pet> { return this.http.post<Pet>(`${this.baseUrl}/clientes/${clientId}/mascotas`, data); }
  startWalkIn(data: { mascota_id: number; servicio_id: number; motivo?: string; es_urgente: boolean }): Observable<VeterinarianAppointment> { return this.http.post<VeterinarianAppointment>(`${this.baseUrl}/atenciones/iniciar`, data); }
  getNotifications(): Observable<Notification[]> { return this.http.get<Notification[]>(`${environment.apiUrl}/portal/notificaciones`); }
  markNotificationRead(id: number): Observable<Notification> { return this.http.patch<Notification>(`${environment.apiUrl}/portal/notificaciones/${id}/leer`, {}); }
}
