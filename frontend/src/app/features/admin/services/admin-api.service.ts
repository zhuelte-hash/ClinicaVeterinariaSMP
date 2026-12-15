import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable, Subject, map, tap } from 'rxjs';
import { environment } from '../../../../environments/environment';
import { VeterinarianClinicalRecord } from '../../veterinarian/veterinarian.models';
import { AttendanceContext } from '../../messaging/manual-messaging.models';
import { PAGE_SIZE, readPage } from '../../../core/utils/pagination';

export interface AdminProduct { id: number; sku: string; nombre: string; precio_venta: number | null; stock_actual: number; stock_minimo: number; activo: boolean; imagen_url: string; categoria_id: number; categoria_nombre: string; proveedor_id: number | null; descripcion: string | null; especies: string[]; unidad_medida: string; fraccionable: boolean; requiere_vencimiento: boolean; costo_unitario: number; marca?: string | null; presentacion?: string | null; subcategoria?: string | null; es_demostracion?: boolean; catalogo_origen?: { precio_compra?: string | null; tipo_precio_compra?: string; stock_inicial?: number; stock_demostracion?: boolean; fecha_vencimiento?: string | null; vencimiento_ficticio?: boolean; fecha_consulta?: string } | null; }
export interface AdminClient { id: number; nombre: string; correo: string; telefono: string | null; direccion: string | null; mascotas: number; citas: number; ultima_cita: string | null; }
export interface CatalogOption { id: number; nombre: string; }
export interface ProductCatalog { categorias: CatalogOption[]; proveedores: CatalogOption[]; }
export interface ProductSummary { total: number; bajo_stock: number; unidades: { unidad: string; cantidad: number | string }[]; productos_bajo_stock: AdminProduct[]; mayor_stock: AdminProduct[]; }
export interface AdminCategory { id: number; nombre: string; productos: number; }
export interface ProductCreate { categoria_id: number; proveedor_id: number | null; sku: string; nombre: string; precio_venta: number | null; stock_actual: number; stock_minimo: number; imagen_url: string; descripcion?: string | null; especies?: string[]; unidad_medida?: string; fraccionable?: boolean; requiere_vencimiento?: boolean; costo_unitario?: number; marca?: string | null; presentacion?: string | null; subcategoria?: string | null; }
export interface AdminAppointment { id: number; fecha_hora_programada: string; fecha_hora_fin_programada: string; estado: string; cliente_nombre: string; mascota_nombre: string; servicio_nombre: string; veterinario_id: number | null; veterinario_nombre: string | null; nota_coordinacion: string | null; es_urgente: boolean; asistencia_confirmada_en?: string | null; }
export interface AppointmentReport { fecha_inicial: string; fecha_final: string; total: number; urgentes: number; por_estado: Record<string, number>; }
export interface Supplier { id: number; razon_social: string; productos: number; }
export interface InventoryAdjustment { id: number; producto_id: number; producto_nombre: string; usuario_id: number; usuario_nombre: string; cantidad_anterior: number; cantidad_nueva: number; motivo: string; fecha: string; }
export interface AdminNotification { id: number; cita_id: number | null; tipo: string; titulo: string; mensaje: string; leida: boolean; fecha_creacion: string; }
export interface AdminSale { id: number; codigo_orden: string; fecha_emision: string; cajero_nombre: string; cliente_nombre: string | null; total: number; medio_pago: string | null; }
export interface SalesDay { fecha: string; total: number; ventas: AdminSale[]; }
export interface Sale { id: number; codigo_orden: string; fecha_emision: string; cajero_id: number; cajero_nombre: string; cliente_nombre: string | null; medio_pago: string; subtotal: string; descuento: string; impuesto: string; total: string; estado: 'PAGADA' | 'ANULADA' | 'PENDIENTE'; }
export interface SaleDetail extends Sale { detalles: { producto_id: number | null; servicio_id: number | null; nombre: string; cantidad: number; precio_unitario: string; subtotal: string }[]; }
export interface SalesPage { total: number; pagina: number; tamano_pagina: number; ventas: Sale[]; }
export interface SalesSummary { total_ventas: string; cantidad_ventas: number; ticket_promedio: string; productos_vendidos: number; }
export interface SalesFilters { fecha_inicial?: string; fecha_final?: string; numero_venta?: string; estado?: string; metodo_pago?: string; cajero_id?: number; producto_id?: number; pagina?: number; tamano_pagina?: number; }
export type Role = 'administrador' | 'veterinario' | 'cajero' | 'cliente';
export interface RolePermission { rol: Role; modulo: string; puede_ver: boolean; puede_crear: boolean; puede_editar: boolean; puede_eliminar: boolean; puede_aprobar: boolean; }
export interface AdminUserNotification { id: number; usuario_id: number; usuario_nombre: string; tipo: string; titulo: string; mensaje: string; leida: boolean; fecha_creacion: string; }
export type AdminClinicalRecord = VeterinarianClinicalRecord;
export interface AdminSettings { nombre: string; correo: string; telefono: string; direccion: string; umbral_stock_bajo: number; recordatorios_citas: boolean; alertas_stock: boolean; }

@Injectable({ providedIn: 'root' })
export class AdminApiService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = `${environment.apiUrl}/admin`;
  readonly notificationChanges = new Subject<void>();
  private normalizeProduct(product: AdminProduct): AdminProduct { return { ...product, precio_venta: product.precio_venta === null ? null : Number(product.precio_venta), costo_unitario: Number(product.costo_unitario) }; }
  getProducts(): Observable<AdminProduct[]> { return this.http.get<AdminProduct[]>(`${this.baseUrl}/productos`).pipe(map((items) => items.map((item) => this.normalizeProduct(item)))); }
  getProductsPage(page = 1, q = '', category = '', missingPhoto = false) {
    return this.http.get<AdminProduct[]>(`${this.baseUrl}/productos`, { observe: 'response', params: {
      pagina: page, tamano_pagina: PAGE_SIZE, q, ...(category ? { categoria_id: category } : {}), sin_foto: missingPhoto,
    } }).pipe(map(response => { const result = readPage(response, page); return { ...result, items: result.items.map(item => this.normalizeProduct(item)) }; }));
  }
  getProductSummary(inventory = false) { return this.http.get<ProductSummary>(`${this.baseUrl}/${inventory ? 'inventario' : 'productos'}/resumen`); }
  getProductCatalog(): Observable<ProductCatalog> { return this.http.get<ProductCatalog>(`${this.baseUrl}/productos/catalogo`); }
  getCategories(): Observable<AdminCategory[]> { return this.http.get<AdminCategory[]>(`${this.baseUrl}/categorias`); }
  createCategory(nombre: string): Observable<AdminCategory> { return this.http.post<AdminCategory>(`${this.baseUrl}/categorias`, { nombre }); }
  updateCategory(id: number, nombre: string): Observable<AdminCategory> { return this.http.patch<AdminCategory>(`${this.baseUrl}/categorias/${id}`, { nombre }); }
  deleteCategory(id: number): Observable<void> { return this.http.delete<void>(`${this.baseUrl}/categorias/${id}`); }
  createProduct(data: ProductCreate): Observable<AdminProduct> { return this.http.post<AdminProduct>(`${this.baseUrl}/productos`, data).pipe(map((item) => this.normalizeProduct(item))); }
  updateProduct(id: number, data: Partial<Omit<ProductCreate, 'stock_actual'>>): Observable<AdminProduct> { return this.http.patch<AdminProduct>(`${this.baseUrl}/productos/${id}`, data).pipe(map((item) => this.normalizeProduct(item))); }
  getInventory(): Observable<AdminProduct[]> { return this.http.get<AdminProduct[]>(`${this.baseUrl}/inventario`).pipe(map((items) => items.map((item) => this.normalizeProduct(item)))); }
  getInventoryPage(page = 1, q = '', onlyLow = false) {
    return this.http.get<AdminProduct[]>(`${this.baseUrl}/inventario`, { observe: 'response', params: {
      pagina: page, tamano_pagina: PAGE_SIZE, q, solo_bajo_stock: onlyLow,
    } }).pipe(map(response => { const result = readPage(response, page); return { ...result, items: result.items.map(item => this.normalizeProduct(item)) }; }));
  }
  getClients(): Observable<AdminClient[]> { return this.http.get<AdminClient[]>(`${this.baseUrl}/clientes`); }
  updateStock(id: number, stock: number, previous: number, reason: string): Observable<AdminProduct> { return this.http.patch<AdminProduct>(`${this.baseUrl}/inventario/${id}`, { stock_actual: stock, stock_anterior: previous, motivo: reason }).pipe(map((item) => this.normalizeProduct(item))); }
  getStockAdjustments(): Observable<InventoryAdjustment[]> { return this.http.get<InventoryAdjustment[]>(`${this.baseUrl}/ajustes-inventario`); }
  getStockAdjustmentsPage(page = 1) { return this.http.get<InventoryAdjustment[]>(`${this.baseUrl}/ajustes-inventario`, {
    observe: 'response', params: { pagina: page, tamano_pagina: PAGE_SIZE },
  }).pipe(map(response => readPage(response, page))); }
  getSuppliers(): Observable<Supplier[]> { return this.http.get<Supplier[]>(`${this.baseUrl}/proveedores`); }
  createSupplier(razon_social: string): Observable<Supplier> { return this.http.post<Supplier>(`${this.baseUrl}/proveedores`, { razon_social }); }
  updateSupplier(id: number, razon_social: string): Observable<Supplier> { return this.http.patch<Supplier>(`${this.baseUrl}/proveedores/${id}`, { razon_social }); }
  uploadProductImage(image: File): Observable<{ url: string }> { const form = new FormData(); form.append('image', image); return this.http.post<{ url: string }>(`${this.baseUrl}/productos/imagen`, form); }
  deactivateProduct(id: number): Observable<void> { return this.http.delete<void>(`${this.baseUrl}/productos/${id}`); }
  getAppointments(date?: string, status?: string, endDate?: string, urgent = false): Observable<AdminAppointment[]> { const params: Record<string, string> = {}; if (date) params[endDate ? 'fecha_inicial' : 'fecha'] = date; if (endDate) params['fecha_final'] = endDate; if (status) params['estado'] = status; if (urgent) params['solo_urgentes'] = 'true'; return this.http.get<AdminAppointment[]>(`${this.baseUrl}/citas`, { params }); }
  getAppointmentReport(start: string, end: string): Observable<AppointmentReport> { return this.http.get<AppointmentReport>(`${this.baseUrl}/citas/reporte`, { params: { fecha_inicial: start, fecha_final: end } }); }
  getNotifications(): Observable<AdminNotification[]> { return this.http.get<AdminNotification[]>(`${environment.apiUrl}/portal/notificaciones`); }
  getAppointmentVeterinarians(): Observable<CatalogOption[]> { return this.http.get<CatalogOption[]>(`${this.baseUrl}/citas/veterinarios`); }
  updateAppointment(id: number, data: { estado?: string; fecha_hora_programada?: string; veterinario_id?: number | null; nota_coordinacion?: string }): Observable<AdminAppointment> { return this.http.patch<AdminAppointment>(`${this.baseUrl}/citas/${id}`, data); }
  registerManualAttendance(id: number, data: { telefono_remitente: string; referencia: string }): Observable<{ cita_id: number; asistencia_confirmada_en: string }> { return this.http.post<{ cita_id: number; asistencia_confirmada_en: string }>(`${this.baseUrl}/operaciones/citas/${id}/asistencia-manual`, data); }
  getManualAttendance(id: number): Observable<AttendanceContext> { return this.http.get<AttendanceContext>(`${this.baseUrl}/operaciones/citas/${id}/asistencia-manual`); }
  getClinicalRecords(): Observable<AdminClinicalRecord[]> { return this.http.get<AdminClinicalRecord[]>(`${this.baseUrl}/historial-clinico`); }
  getAdminNotifications(unread = false): Observable<AdminUserNotification[]> { return this.http.get<AdminUserNotification[]>(`${this.baseUrl}/notificaciones`, { params: unread ? { no_leidas: 'true' } : {} }); }
  createNotification(data: { usuario_id: number; tipo: string; titulo: string; mensaje: string }): Observable<AdminUserNotification> { return this.http.post<AdminUserNotification>(`${this.baseUrl}/notificaciones`, data); }
  markAllNotifications(): Observable<void> { return this.http.post<void>(`${this.baseUrl}/notificaciones/marcar-leidas`, {}).pipe(tap(() => this.notificationChanges.next())); }
  markNotificationRead(id: number): Observable<AdminNotification> { return this.http.patch<AdminNotification>(`${environment.apiUrl}/portal/notificaciones/${id}/leer`, {}).pipe(tap(() => this.notificationChanges.next())); }
  getSettings(): Observable<AdminSettings> { return this.http.get<AdminSettings>(`${this.baseUrl}/configuracion`); }
  updateSettings(data: AdminSettings): Observable<AdminSettings> { return this.http.patch<AdminSettings>(`${this.baseUrl}/configuracion`, data); }
  getSalesDay(date?: string): Observable<SalesDay> { const params: Record<string, string> = {}; if (date) params['fecha'] = date; return this.http.get<SalesDay>(`${this.baseUrl}/ventas/dia`, { params }).pipe(map(report => ({ ...report, total: Number(report.total), ventas: report.ventas.map(sale => ({ ...sale, total: Number(sale.total) })) }))); }
  private salesParams(filters: SalesFilters): Record<string, string> { return Object.fromEntries(Object.entries(filters).filter(([, value]) => value !== undefined && value !== '').map(([key, value]) => [key, String(value)])); }
  getSales(filters: SalesFilters): Observable<SalesPage> { return this.http.get<SalesPage>(`${environment.apiUrl}/api/admin/ventas`, { params: this.salesParams(filters) }); }
  getSalesSummary(filters: SalesFilters): Observable<SalesSummary> { return this.http.get<SalesSummary>(`${environment.apiUrl}/api/admin/ventas/resumen`, { params: this.salesParams(filters) }); }
  getSale(id: number): Observable<SaleDetail> { return this.http.get<SaleDetail>(`${environment.apiUrl}/api/admin/ventas/${id}`); }
  voidSale(id: number): Observable<SaleDetail> { return this.http.post<SaleDetail>(`${environment.apiUrl}/api/admin/ventas/${id}/anular`, {}); }
  getPermissions(): Observable<RolePermission[]> { return this.http.get<RolePermission[]>(`${this.baseUrl}/permisos`); }
  applyRecommendedPermissions(role?: Role): Observable<RolePermission[]> { return this.http.post<RolePermission[]>(`${this.baseUrl}/permisos${role ? `/${role}` : ''}/recomendados`, {}); }
  updatePermission(role: Role, module: string, data: Omit<RolePermission, 'rol' | 'modulo'>): Observable<RolePermission> { return this.http.put<RolePermission>(`${this.baseUrl}/permisos/${role}/${module}`, data); }
}
