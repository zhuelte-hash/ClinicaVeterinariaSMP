import { HttpClient } from '@angular/common/http';
import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, inject, input, OnInit, signal } from '@angular/core';
import { environment } from '../../../environments/environment';
import { ClinicalRecord } from './appointments.models';

@Component({
  selector: 'app-pet-laboratory-results',
  standalone: true,
  imports: [DatePipe],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section class="rounded-xl border border-teal-200 bg-white p-4" [attr.aria-label]="'Resultados de laboratorio de ' + petName()">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <h2 class="font-bold">Resultados de laboratorio de {{ petName() }}</h2>
        <button type="button" class="font-bold text-brand-600" [disabled]="loading()" (click)="load()">Actualizar resultados</button>
      </div>
      @if (loading()) { <p role="status" class="mt-3 text-sm">Cargando resultados…</p> }
      @if (error()) { <p role="alert" class="mt-3 text-sm text-rose-700">{{ error() }}</p> }
      @if (!loading() && !error()) {
        @for (record of records(); track record.id) {
          <article class="mt-4 space-y-3 rounded-xl bg-slate-50 p-4">
            <h3 class="font-bold">{{ record.servicio_nombre }} · Atención #{{ record.id }}</h3>
            <p class="text-sm text-slate-600">{{ record.fecha_inicio | date:'dd/MM/yyyy' }} · {{ record.veterinario_nombre }}</p>
            @if (record.examenes_resultados) { <p class="whitespace-pre-wrap text-sm">{{ record.examenes_resultados }}</p> }
            @for (exam of record.ordenes_examen || []; track exam.id) {
              @if (exam.resultado || exam.interpretacion) {
                <div class="space-y-2 border-t border-slate-200 pt-3 text-sm">
                  <h4 class="font-bold">{{ exam.tipo }}</h4>
                  @if (exam.resultado) { <p class="whitespace-pre-wrap">{{ exam.resultado }}</p> }
                  @if (exam.interpretacion) { <p class="whitespace-pre-wrap">Interpretación: {{ exam.interpretacion }}</p> }
                </div>
              }
            }
            @for (file of record.archivos || []; track file.id) {
              @if (file.tipo_examen.toLowerCase().includes('laboratorio')) {
                <button type="button" class="block font-bold text-brand-600" [disabled]="downloading() !== null" (click)="download(file)">
                  {{ downloading() === file.id ? 'Descargando…' : 'Descargar resultado de laboratorio' }} · {{ file.fecha_estudio | date:'dd/MM/yyyy' }}
                </button>
              }
            }
          </article>
        } @empty { <p class="mt-3 text-sm text-slate-600">Todavía no hay resultados de laboratorio disponibles.</p> }
      }
      @if (downloadError()) { <p role="alert" class="mt-3 text-sm text-rose-700">{{ downloadError() }}</p> }
    </section>
  `,
})
export class PetLaboratoryResultsComponent implements OnInit {
  private readonly http = inject(HttpClient);
  readonly petId = input.required<number>();
  readonly petName = input.required<string>();
  readonly records = signal<ClinicalRecord[]>([]);
  readonly loading = signal(false);
  readonly error = signal('');
  readonly downloading = signal<number | null>(null);
  readonly downloadError = signal('');

  ngOnInit(): void { this.load(); }

  load(): void {
    this.loading.set(true); this.error.set('');
    this.http.get<ClinicalRecord[]>(`${environment.apiUrl}/portal/mascotas/${this.petId()}/historial`).subscribe({
      next: records => {
        this.records.set(records.filter(record => record.examenes_resultados?.trim()
          || record.ordenes_examen?.some(exam => exam.resultado || exam.interpretacion)
          || record.archivos?.some(file => file.tipo_examen.toLowerCase().includes('laboratorio'))));
        this.loading.set(false);
      },
      error: () => { this.error.set('No se pudieron cargar los resultados. Pulsa Actualizar resultados para reintentar.'); this.loading.set(false); },
    });
  }

  download(file: NonNullable<ClinicalRecord['archivos']>[number]): void {
    if (this.downloading() !== null) return;
    this.downloading.set(file.id); this.downloadError.set('');
    this.http.get(`${environment.apiUrl}${file.archivo_ruta}`, { responseType: 'blob' }).subscribe({
      next: blob => {
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        const extension = ({ 'application/pdf': 'pdf', 'image/png': 'png', 'image/jpeg': 'jpg', 'image/webp': 'webp' } as Record<string, string>)[blob.type] || 'bin';
        link.download = `laboratorio-${file.id}.${extension}`;
        link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
        this.downloading.set(null);
      },
      error: () => { this.downloadError.set('No se pudo descargar el resultado. Actualiza los resultados e intenta nuevamente.'); this.downloading.set(null); },
    });
  }
}
