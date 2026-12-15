import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { finalize, forkJoin } from 'rxjs';
import { NoticeService } from '../../../../core/services/notice.service';
import { AdminApiService, AdminProduct, InventoryAdjustment, ProductSummary } from '../../services/admin-api.service';
import { PageHeaderComponent } from '../../shared/page-header.component';
import { InventoryMovement, OperationsApiService, operationError } from '../../services/operations-api.service';
import { InventoryValuationComponent } from './inventory-valuation.component';
import { PaginationComponent } from '../../shared/pagination.component';

@Component({ selector: 'app-admin-inventario', standalone: true, imports: [FormsModule, PageHeaderComponent, InventoryValuationComponent, PaginationComponent], templateUrl: './inventario.component.html', styleUrl: '../../shared/admin-ui.css' })
export class InventarioComponent {
  private readonly api = inject(AdminApiService);
  private readonly operations = inject(OperationsApiService);
  readonly movements = signal<InventoryMovement[]>([]); readonly kardexLoading = signal(false); readonly kardexError = signal('');
  kardexProduct = 0; kardexStart = ''; kardexEnd = ''; kardexKind = ''; private kardexVersion = 0;
  private readonly notice = inject(NoticeService);
  readonly query = signal('');
  readonly onlyLow = signal(false);
  readonly editing = signal<AdminProduct | null>(null);
  readonly products = signal<AdminProduct[]>([]);
  readonly loading = signal(false);
  readonly saving = signal(false);
  readonly error = signal('');
  stock = 0;
  reason = '';
  readonly adjustments = signal<InventoryAdjustment[]>([]);
  readonly page = signal(1); readonly total = signal(0);
  readonly adjustmentPage = signal(1); readonly adjustmentTotal = signal(0); readonly adjustmentLoading = signal(false);
  readonly summary = signal<ProductSummary | null>(null);
  readonly kardexSelected = signal<AdminProduct | null>(null);
  readonly kardexOptions = computed(() => { const selected = this.kardexSelected(); return selected && !this.products().some(p => p.id === selected.id) ? [selected, ...this.products()] : this.products(); });
  private loadVersion = 0; private adjustmentVersion = 0;
  readonly items = computed(() => this.products());
  readonly lowCount = computed(() => this.summary()?.bajo_stock ?? 0);
  readonly units = computed(() => this.summary()?.unidades.map(row => `${Number(row.cantidad).toLocaleString('es-PE', { maximumFractionDigits: 3 })} ${row.unidad}`).join(' · ') || 'Sin existencias');

  constructor() { this.load(); this.loadAdjustments(); }
  load(page = this.page()): void {
    const version = ++this.loadVersion; this.loading.set(true);
    forkJoin({ products: this.api.getInventoryPage(page, this.query(), this.onlyLow()), summary: this.api.getProductSummary(true) }).pipe(finalize(() => { if (version === this.loadVersion) this.loading.set(false); })).subscribe({
      next: ({ products, summary }) => { if (version !== this.loadVersion) return; this.page.set(page); this.total.set(products.total); this.products.set(products.items); this.summary.set(summary); this.error.set(''); },
      error: (error: unknown) => { if (version === this.loadVersion) this.error.set(this.errorText(error)); },
    });
  }
  loadAdjustments(page = this.adjustmentPage()): void {
    const version = ++this.adjustmentVersion; this.adjustmentLoading.set(true);
    this.api.getStockAdjustmentsPage(page).pipe(finalize(() => { if (version === this.adjustmentVersion) this.adjustmentLoading.set(false); })).subscribe({
      next: result => { if (version !== this.adjustmentVersion) return; this.adjustments.set(result.items); this.adjustmentPage.set(page); this.adjustmentTotal.set(result.total); },
      error: error => { if (version === this.adjustmentVersion) this.error.set(this.errorText(error)); },
    });
  }
  edit(item: AdminProduct): void { this.editing.set(item); this.stock = item.stock_actual; this.reason = ''; this.error.set(''); }
  loadKardex(): void {
    this.kardexSelected.set(this.kardexOptions().find(p => p.id === this.kardexProduct) ?? null);
    const version = ++this.kardexVersion;
    this.movements.set([]); this.kardexError.set('');
    if (!this.kardexProduct) { this.kardexLoading.set(false); return; }
    if (this.kardexStart && this.kardexEnd && this.kardexStart > this.kardexEnd) { this.kardexLoading.set(false); this.kardexError.set('La fecha inicial no puede ser posterior a la final.'); return; }
    const params: Record<string, string> = {};
    if (this.kardexStart) params['desde'] = this.kardexStart;
    if (this.kardexEnd) params['hasta'] = this.kardexEnd;
    if (this.kardexKind) params['tipo'] = this.kardexKind;
    this.kardexLoading.set(true);
    this.operations.kardex(this.kardexProduct, params).subscribe({ next: rows => { if (version === this.kardexVersion) { this.movements.set(rows); this.kardexLoading.set(false); } }, error: error => { if (version === this.kardexVersion) { this.kardexError.set(operationError(error)); this.kardexLoading.set(false); } } });
  }
  movementDate(value: string): string { return new Intl.DateTimeFormat('es-PE', { dateStyle: 'short', timeStyle: 'short', timeZone: 'America/Lima' }).format(new Date(value)); }
  save(): void {
    const item = this.editing();
    if (!item || this.saving() || !Number.isFinite(this.stock) || (!item.fraccionable && !Number.isInteger(this.stock)) || this.stock < 0) {
      this.error.set('Ingresa una cantidad mayor o igual a cero que respete la unidad del producto.');
      return;
    }
    if (this.reason.trim().length < 3) { this.error.set('Indica el motivo del ajuste (mínimo 3 caracteres).'); return; }
    this.saving.set(true);
    this.api.updateStock(item.id, this.stock, item.stock_actual, this.reason.trim()).pipe(finalize(() => this.saving.set(false))).subscribe({
      next: (updated) => {
        this.products.update((items) => items.map((product) => product.id === updated.id ? updated : product));
        this.editing.set(null);
        this.notice.show('Existencia actualizada');
        this.load();
        this.loadAdjustments(1);
      },
      error: (error: unknown) => this.error.set(this.errorText(error)),
    });
  }
  private errorText(error: unknown): string {
    return error instanceof HttpErrorResponse && typeof error.error?.detail === 'string' ? error.error.detail : 'No se pudo actualizar el inventario.';
  }
}
