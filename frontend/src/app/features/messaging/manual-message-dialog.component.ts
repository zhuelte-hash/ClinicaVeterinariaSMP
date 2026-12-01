import { DIALOG_DATA, DialogRef } from '@angular/cdk/dialog';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, DestroyRef, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { finalize } from 'rxjs';
import { environment } from '../../../environments/environment';
import { operationError } from '../admin/services/operations-api.service';
import { MessageDialogData, MessageDialogResult } from './manual-messaging.models';

@Component({
  selector: 'app-manual-message-dialog', standalone: true,
  host: { class: 'clinic-panel admin-app clinic-dialog-surface' },
  template: `
    <section class="admin-card grid gap-4 p-5" aria-labelledby="prepared-message-title">
      <header class="flex items-start justify-between gap-3"><div><h2 id="prepared-message-title" class="text-xl font-bold">Mensaje preparado #{{ data.message.id }}</h2><p class="mt-1 font-semibold">{{ data.eventLabel }}{{ data.operationLabel ? ' · ' + data.operationLabel : '' }}</p></div><button type="button" class="admin-secondary shrink-0" (click)="close()" [disabled]="busy()" aria-label="Cerrar mensaje preparado">Cerrar</button></header>
      <p>Destinatario: <b>{{ data.message.destinatario }}</b></p>
      <label>Texto para WhatsApp<textarea class="admin-input" rows="6" readonly [value]="data.message.contenido"></textarea></label>
      <p class="dialog-muted text-sm">{{ data.message.instrucciones }}</p>
      @if (error()) { <p role="alert" class="text-rose-700">{{ error() }}</p> }
      @if (notice()) { <p role="status" class="text-teal-700">{{ notice() }}</p> }
      <div class="flex flex-wrap gap-2">
        <a class="admin-primary" [href]="data.message.whatsapp_url" target="_blank" rel="noopener noreferrer">Abrir chat de WhatsApp</a>
        <button type="button" class="admin-secondary" (click)="copy()" [disabled]="busy()">Copiar mensaje</button>
        @if (data.message.documento_disponible) { <button type="button" class="admin-secondary" (click)="download()" [disabled]="busy()">Descargar PDF del aviso</button> }
        <button type="button" class="admin-secondary" (click)="finish()" [disabled]="busy()">{{ busy() ? 'Procesando…' : 'Registrar gestión manual' }}</button>
      </div>
      @if (data.message.evento === 'laboratorio' || data.message.evento === 'encuesta') { <p class="dialog-muted break-words text-sm">Dirección usada en el enlace: {{ applicationUrl }}. Debe ser accesible para el destinatario.</p> }
    </section>
  `,
})
export class ManualMessageDialogComponent {
  readonly data = inject<MessageDialogData>(DIALOG_DATA);
  private readonly ref = inject<DialogRef<MessageDialogResult>>(DialogRef);
  private readonly http = inject(HttpClient);
  private readonly destroy = inject(DestroyRef);
  private readonly base = `${environment.apiUrl}/operaciones/comunicaciones/manuales`;
  readonly applicationUrl = window.location.origin;
  readonly busy = signal(false); readonly error = signal(''); readonly notice = signal(this.data.notice || '');
  copy(): void {
    if (!navigator.clipboard) { this.notice.set('Selecciona el texto y cópialo para pegarlo en WhatsApp.'); return; }
    navigator.clipboard.writeText(this.data.message.contenido).then(() => this.notice.set('Mensaje copiado.'), () => this.notice.set('Selecciona el texto y cópialo para pegarlo en WhatsApp.'));
  }
  download(): void {
    if (this.busy()) return;
    this.busy.set(true); this.error.set('');
    this.http.post(`${this.base}/${this.data.message.id}/pdf`, { url_aplicacion: this.applicationUrl }, { responseType: 'blob' }).pipe(takeUntilDestroyed(this.destroy), finalize(() => this.busy.set(false))).subscribe({
      next: blob => {
        const url = URL.createObjectURL(blob); const anchor = document.createElement('a');
        anchor.href = url; anchor.download = `aviso-${this.data.message.id}.pdf`; anchor.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }, error: () => this.error.set('No se pudo descargar el PDF. Cierra el mensaje y vuelve a preparar el aviso.'),
    });
  }
  finish(): void {
    if (this.busy()) return;
    this.busy.set(true); this.ref.disableClose = true; this.error.set('');
    this.http.post(`${this.base}/${this.data.message.id}/gestionar`, { url_aplicacion: this.applicationUrl }).pipe(takeUntilDestroyed(this.destroy), finalize(() => { this.busy.set(false); this.ref.disableClose = false; })).subscribe({
      next: () => this.ref.close({ managed: true }),
      error: error => {
        const detail = operationError(error);
        if (error instanceof HttpErrorResponse && error.status === 409) this.ref.close({ error: detail });
        else this.error.set(detail);
      },
    });
  }
  close(): void { if (!this.busy()) this.ref.close(); }
}
