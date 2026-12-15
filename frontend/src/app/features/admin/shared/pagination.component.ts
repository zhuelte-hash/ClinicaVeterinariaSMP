import { Component, computed, input, output } from '@angular/core';
import { PAGE_SIZE } from '../../../core/utils/pagination';

@Component({ selector: 'admin-pagination', standalone: true, template: `
  <nav class="my-4 flex flex-wrap items-center justify-between gap-3" [attr.aria-label]="label()">
    <p aria-live="polite" class="text-sm text-slate-600">Página {{ page() }} de {{ pages() }} · {{ total() }} registros</p>
    <div class="flex gap-3">
      <button type="button" class="rounded-lg border px-4 py-2 disabled:opacity-40" [disabled]="busy() || page() <= 1" (click)="pageChange.emit(page() - 1)">Anterior</button>
      <button type="button" class="rounded-lg border px-4 py-2 disabled:opacity-40" [disabled]="busy() || page() >= pages()" (click)="pageChange.emit(page() + 1)">Siguiente</button>
    </div>
  </nav>
` })
export class PaginationComponent {
  readonly page = input(1); readonly total = input(0); readonly size = input(PAGE_SIZE);
  readonly busy = input(false); readonly label = input('Paginación');
  readonly pageChange = output<number>();
  readonly pages = computed(() => Math.max(1, Math.ceil(this.total() / this.size())));
}
