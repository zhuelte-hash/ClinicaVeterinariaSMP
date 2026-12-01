import { DIALOG_DATA, DialogRef } from '@angular/cdk/dialog';
import { afterNextRender, Component, DestroyRef, ElementRef, inject, Injector, signal, viewChild } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { finalize } from 'rxjs';
import { AdminApiService, AdminAppointment } from '../admin/services/admin-api.service';
import { operationError } from '../admin/services/operations-api.service';
import { clinicToday } from '../veterinarian/veterinarian.models';
import { AttendanceContext, AttendanceDialogData, AttendanceDialogResult } from './manual-messaging.models';

@Component({
  selector: 'app-manual-attendance-dialog', standalone: true, imports: [FormsModule],
  host: { class: 'clinic-panel admin-app clinic-dialog-surface' },
  template: `
    <section class="admin-card grid gap-4 p-5" aria-labelledby="attendance-dialog-title">
      <header class="flex items-start justify-between gap-3">
        <h2 id="attendance-dialog-title" class="text-xl font-bold">Registrar confirmación recibida{{ selectedId ? ' · Cita #' + selectedId : '' }}</h2>
        <button type="button" class="admin-secondary shrink-0" aria-label="Cerrar registro de asistencia" (click)="close()" [disabled]="saving()">Cerrar</button>
      </header>
      @if (!data.citaId) {
        <label>Cita para registrar<select class="admin-input" [ngModel]="selectedId" (ngModelChange)="selectAppointment($event)">
          <option [ngValue]="null">Selecciona una cita</option>
          @for (item of appointments(); track item.id) { <option [ngValue]="item.id">#{{ item.id }} · {{ item.mascota_nombre }} · {{ date(item.fecha_hora_programada) }}</option> }
        </select></label>
      }
      @if (loading()) { <p role="status">Preparando datos y mensaje de asistencia…</p> }
      @if (!loading() && !data.citaId && !appointments().length && !error()) { <p class="dialog-muted" role="status">No hay citas futuras de hoy o mañana pendientes de confirmar asistencia.</p> }
      @if (error()) { <p role="alert" class="text-rose-700">{{ error() }}</p> }
      @if (context(); as item) {
        <p><b>{{ item.mascota_nombre }}</b> · {{ item.cliente_nombre }}<br>{{ date(item.fecha_hora_programada) }}</p>
        @if (item.asistencia_confirmada_en) {
          <p class="text-teal-700" role="status">Asistencia confirmada por WhatsApp · {{ date(item.asistencia_confirmada_en) }}</p>
        } @else if (item.puede_registrar) {
          <details class="rounded-xl border p-3">
            <summary class="cursor-pointer font-bold">Mensaje listo para solicitar la asistencia</summary>
            <label class="mt-3 block">Mensaje de solicitud de asistencia<textarea class="admin-input mt-1" rows="4" readonly [value]="item.mensaje_solicitud"></textarea></label>
            <div class="mt-3 flex flex-wrap gap-2"><a class="admin-secondary" [href]="item.whatsapp_url" target="_blank" rel="noopener noreferrer">Enviar solicitud por WhatsApp</a><button type="button" class="admin-secondary" (click)="copyRequest()">Copiar solicitud</button></div>
          </details>
          <p class="dialog-muted text-sm">Cuando recibas la respuesta del propietario, verifica su teléfono y pega el mensaje completo de WhatsApp. El sistema extrae su referencia; no necesitas escribir el código a mano.</p>
          <form class="grid gap-3" #fields="ngForm" (ngSubmit)="fields.valid && referenceValid() && register()">
            <label>Teléfono del mensaje recibido<input #phoneInput class="admin-input" name="attendancePhone" type="tel" required minlength="9" maxlength="30" [(ngModel)]="form.telefono_remitente"></label>
            <p class="dialog-muted text-sm">Contacto de la reserva: {{ item.telefono_contacto }}. Comprueba el remitente real en WhatsApp.</p>
            <label>Referencia o mensaje de confirmación recibido<textarea class="admin-input" name="attendanceReference" required minlength="16" maxlength="1000" rows="3" [(ngModel)]="form.referencia" [placeholder]="'Pega la respuesta que contiene ASISTIRE ' + item.cita_id + ' y su código'"></textarea></label>
            @if (form.referencia && !referenceValid()) { <p class="text-rose-700 text-sm" role="status">Incluye una sola referencia completa ASISTIRE {{ item.cita_id }} y el código de 16 caracteres recibido.</p> }
            <button class="admin-primary justify-self-start" [disabled]="saving() || fields.invalid || !referenceValid()">{{ saving() ? 'Registrando…' : 'Registrar confirmación de asistencia' }}</button>
          </form>
        } @else { <p class="dialog-muted" role="status">{{ item.motivo }}</p> }
      }
      @if (notice()) { <p class="text-teal-700" role="status">{{ notice() }}</p> }
    </section>
  `,
})
export class ManualAttendanceDialogComponent {
  readonly data = inject<AttendanceDialogData>(DIALOG_DATA);
  private readonly ref = inject<DialogRef<AttendanceDialogResult>>(DialogRef);
  private readonly api = inject(AdminApiService);
  private readonly destroy = inject(DestroyRef);
  private readonly injector = inject(Injector);
  private readonly phone = viewChild<ElementRef<HTMLInputElement>>('phoneInput');
  readonly context = signal<AttendanceContext | null>(null);
  readonly appointments = signal<AdminAppointment[]>([]);
  readonly loading = signal(false); readonly saving = signal(false);
  readonly error = signal(''); readonly notice = signal('');
  selectedId: number | null = this.data.citaId || null;
  form = { telefono_remitente: '', referencia: '' };
  private version = 0;

  constructor() {
    if (this.selectedId) this.selectAppointment(this.selectedId);
    else {
      this.loading.set(true);
      const tomorrow = new Date(Date.now() + 86400000);
      const end = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Lima' }).format(tomorrow);
      this.api.getAppointments(clinicToday(), undefined, end).pipe(takeUntilDestroyed(this.destroy), finalize(() => this.loading.set(false))).subscribe({
        next: rows => this.appointments.set(rows.filter(item => ['confirmada', 'reprogramada'].includes(item.estado) && !item.asistencia_confirmada_en && Date.parse(item.fecha_hora_programada) > Date.now())),
        error: error => this.error.set(operationError(error)),
      });
    }
  }
  selectAppointment(id: number | null): void {
    this.selectedId = id; this.context.set(null); this.error.set(''); this.notice.set('');
    this.form = { telefono_remitente: '', referencia: '' };
    const version = ++this.version;
    if (!id) { this.loading.set(false); return; }
    this.loading.set(true);
    this.api.getManualAttendance(id).pipe(takeUntilDestroyed(this.destroy), finalize(() => { if (version === this.version) this.loading.set(false); })).subscribe({
      next: item => {
        if (version !== this.version) return;
        this.context.set(item); this.form.telefono_remitente = item.telefono_contacto;
        afterNextRender(() => this.phone()?.nativeElement.focus(), { injector: this.injector });
      }, error: error => { if (version === this.version) this.error.set(operationError(error)); },
    });
  }
  referenceValid(): boolean {
    const references = [...this.form.referencia.matchAll(/\bASISTIR[EÉ]\s+(\d+)\s+([0-9a-f]{16})\b/gi)];
    return references.length === 1 && Number(references[0][1]) === this.selectedId;
  }
  register(): void {
    if (!this.selectedId || this.saving() || !this.referenceValid() || !this.context()?.puede_registrar) return;
    this.saving.set(true); this.ref.disableClose = true; this.error.set('');
    const id = this.selectedId;
    this.api.registerManualAttendance(id, this.form).pipe(takeUntilDestroyed(this.destroy), finalize(() => { this.saving.set(false); this.ref.disableClose = false; })).subscribe({
      next: () => this.ref.close({ registered: true, citaId: id }), error: error => this.error.set(operationError(error)),
    });
  }
  copyRequest(): void {
    const text = this.context()?.mensaje_solicitud; if (!text) return;
    if (!navigator.clipboard) { this.notice.set('Selecciona el mensaje y cópialo para pegarlo en WhatsApp.'); return; }
    navigator.clipboard.writeText(text).then(() => this.notice.set('Solicitud copiada.'), () => this.notice.set('Selecciona el mensaje y cópialo para pegarlo en WhatsApp.'));
  }
  close(): void { if (!this.saving()) this.ref.close(); }
  date(value: string): string { return new Intl.DateTimeFormat('es-PE', { timeZone: 'America/Lima', dateStyle: 'short', timeStyle: 'short' }).format(new Date(value)); }
}
