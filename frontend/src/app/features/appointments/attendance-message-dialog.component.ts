import { DIALOG_DATA, DialogRef } from '@angular/cdk/dialog';
import { HttpClient } from '@angular/common/http';
import { Component, DestroyRef, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { finalize } from 'rxjs';
import { environment } from '../../../environments/environment';
import { operationError } from '../admin/services/operations-api.service';

interface AttendanceMessage { whatsapp_url: string; comando: string; instrucciones: string; }

@Component({
  selector: 'app-attendance-message-dialog', standalone: true,
  host: { class: 'clinic-panel admin-app clinic-dialog-surface' },
  template: `
    <section class="admin-card grid gap-4 p-5" aria-labelledby="attendance-message-title">
      <header class="flex items-start justify-between gap-3"><h2 id="attendance-message-title" class="text-xl font-bold">Mensaje de asistencia · Cita #{{ data.citaId }}</h2><button type="button" class="admin-secondary" (click)="close()" aria-label="Cerrar mensaje de asistencia">Cerrar</button></header>
      @if (loading()) { <p role="status">Preparando tu mensaje de asistencia…</p> }
      @if (error()) { <p role="alert" class="text-rose-700">{{ error() }}</p><button type="button" class="admin-secondary justify-self-start" (click)="load()">Volver a preparar mensaje</button> }
      @if (message(); as item) {
        <label>Mensaje de asistencia<textarea class="admin-input" rows="5" readonly [value]="item.comando"></textarea></label>
        <p class="dialog-muted text-sm">{{ item.instrucciones }}</p>
        <div class="flex flex-wrap gap-2"><a class="admin-primary" [href]="item.whatsapp_url" target="_blank" rel="noopener noreferrer">Abrir WhatsApp para enviar</a><button type="button" class="admin-secondary" (click)="copy()">Copiar mensaje de asistencia</button></div>
      }
      @if (notice()) { <p role="status" class="text-teal-700">{{ notice() }}</p> }
    </section>
  `,
})
export class AttendanceMessageDialogComponent {
  readonly data = inject<{ citaId: number }>(DIALOG_DATA);
  private readonly ref = inject(DialogRef);
  private readonly http = inject(HttpClient);
  private readonly destroy = inject(DestroyRef);
  readonly loading = signal(false); readonly error = signal(''); readonly notice = signal('');
  readonly message = signal<AttendanceMessage | null>(null);
  constructor() { this.load(); }
  load(): void {
    if (this.loading()) return;
    this.loading.set(true); this.error.set(''); this.message.set(null);
    this.http.get<AttendanceMessage>(`${environment.apiUrl}/portal/citas/${this.data.citaId}/asistencia-whatsapp`).pipe(takeUntilDestroyed(this.destroy), finalize(() => this.loading.set(false))).subscribe({ next: item => this.message.set(item), error: error => this.error.set(operationError(error)) });
  }
  copy(): void {
    const text = this.message()?.comando; if (!text) return;
    if (!navigator.clipboard) { this.notice.set('Selecciona el mensaje y cópialo para pegarlo en WhatsApp.'); return; }
    navigator.clipboard.writeText(text).then(() => this.notice.set('Mensaje de asistencia copiado.'), () => this.notice.set('Selecciona el mensaje y cópialo para pegarlo en WhatsApp.'));
  }
  close(): void { this.ref.close(); }
}
