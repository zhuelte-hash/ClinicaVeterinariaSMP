import { expect, test } from '@playwright/test';

const products = Array.from({ length: 21 }, (_, i) => ({
  id: i + 1, sku: `SKU-${String(i + 1).padStart(3, '0')}`, nombre: `Producto ${String(i + 1).padStart(3, '0')}`,
  categoria_id: 1, categoria_nombre: 'Alimentos', proveedor_id: 1, activo: true,
  precio_venta: '10.00', costo_unitario: '5.00', stock_actual: 2, stock_minimo: 3,
  imagen_url: '/logo.png', especies: [], descripcion: null, unidad_medida: 'unidad',
  fraccionable: false, requiere_vencimiento: false,
}));

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('clinic_access_token', 'controlled-browser-session'));
  await page.route('http://localhost:8000/**', async route => {
    const url = new URL(route.request().url());
    const path = url.pathname;
    const json = (body: unknown) => route.fulfill({ json: body });
    if (path === '/auth/me') return json({ id: 4, nombre: 'Administración', correo: 'admin@example.com', tipo: 'administrador', activo: true, sucursal_id: 1 });
    if (path === '/auth/me/permisos') return json(['productos', 'inventario', 'ventas', 'usuarios', 'citas', 'mascotas', 'historias_clinicas'].map(modulo => ({ modulo, puede_ver: true, puede_crear: true, puede_editar: true, puede_eliminar: true, puede_aprobar: true })));
    if (path === '/publico/sucursales') return json([{ id: 1, nombre: 'Principal', activa: true }]);
    if (path.endsWith('/resumen')) return json({ total: 21, bajo_stock: 21, unidades: [{ unidad: 'unidad', cantidad: 42 }], productos_bajo_stock: products.slice(0, 5), mayor_stock: products.slice(0, 3) });
    if (path === '/admin/productos/catalogo') return json({ categorias: [{ id: 1, nombre: 'Alimentos' }], proveedores: [{ id: 1, nombre: 'Proveedor' }] });
    if (path.endsWith('/unidades')) return json([{ codigo: 'unidad', nombre: 'Unidad', dimension: 'conteo', factor_base: 1, fraccionable: false }]);
    if (path === '/admin/operaciones/proveedores') return json([{ id: 1, razon_social: 'Proveedor' }]);
    if (path === '/publico/institucional') return json({ dias_alerta_vencimiento: 30, horarios: [], excepciones: [], galeria: [] });
    if (path === '/admin/operaciones/valorizacion') return json({ metodo: 'Promedio', criterio: 'Costo', total: 210, sin_costo: 0, productos: [] });
    if (['/admin/productos', '/admin/inventario', '/admin/ajustes-inventario', '/admin/operaciones/compras'].includes(path)) {
      const pageNumber = Number(url.searchParams.get('pagina') ?? 1);
      const size = Number(url.searchParams.get('tamano_pagina') ?? 50);
      let rows: unknown[];
      if (path === '/admin/ajustes-inventario') rows = products.map(p => ({ id: p.id, producto_nombre: p.nombre, cantidad_anterior: 1, cantidad_nueva: 2, usuario_nombre: 'Administración', motivo: `Conteo ${p.id}`, fecha: '2026-12-14' }));
      else if (path === '/admin/operaciones/compras') rows = products.map(p => ({ id: p.id, documento: `REC-${String(p.id).padStart(3, '0')}`, proveedor_nombre: 'Proveedor', usuario_nombre: 'Administración', fecha: '2026-12-14T15:00:00Z', total: 10, detalles: [] }));
      else {
        const q = (url.searchParams.get('q') ?? '').toLowerCase();
        rows = products.filter(p => `${p.nombre} ${p.sku}`.toLowerCase().includes(q));
      }
      return route.fulfill({ json: rows.slice((pageNumber - 1) * size, pageNumber * size), headers: {
        'X-Total-Count': String(rows.length), 'X-Page': String(pageNumber), 'X-Page-Size': String(size),
        'Access-Control-Expose-Headers': 'X-Total-Count, X-Page, X-Page-Size',
      } });
    }
    return json([]);
  });
});

test('productos navega y busca fuera de la primera página', async ({ page }) => {
  await page.goto('/admin/productos');
  const nav = page.getByRole('navigation', { name: 'Paginación de productos', exact: true });
  await expect(nav).toContainText('21 registros');
  await expect(page.getByRole('row').filter({ hasText: 'SKU-021' })).toHaveCount(0);
  await nav.getByRole('button', { name: 'Siguiente' }).click();
  await expect(page.getByRole('row').filter({ hasText: 'SKU-021' })).toBeVisible();
  await expect(nav).toContainText('Página 2 de 2');
  await expect(nav.getByRole('button', { name: 'Siguiente' })).toBeDisabled();
  await page.getByPlaceholder('Buscar por nombre, SKU o categoría').fill('SKU-021');
  await expect(nav).toContainText('Página 1 de 1 · 1 registros');
  await expect(page.getByRole('row').filter({ hasText: 'SKU-021' })).toBeVisible();
});

test('inventario y ajustes tienen páginas independientes y resumen global', async ({ page }) => {
  await page.goto('/admin/inventario');
  const inventory = page.getByRole('navigation', { name: 'Paginación de inventario' });
  const adjustments = page.getByRole('navigation', { name: 'Paginación de ajustes' });
  await expect(inventory).toContainText('21 registros');
  await expect(page.getByText('PRODUCTOS ACTIVOS', { exact: true }).locator('..')).toContainText('21');
  await inventory.getByRole('button', { name: 'Siguiente' }).click();
  await expect(inventory).toContainText('Página 2 de 2');
  await expect(adjustments).toContainText('Página 1 de 2');
  await adjustments.getByRole('button', { name: 'Siguiente' }).click();
  await expect(adjustments).toContainText('Página 2 de 2');
  await page.getByPlaceholder('Buscar producto o SKU').fill('SKU-021');
  await expect(inventory).toContainText('1 registros');
  await expect(adjustments).toContainText('Página 2 de 2');
});

test('recepciones conserva el artículo elegido al paginar y buscar productos', async ({ page }) => {
  await page.goto('/admin/recepciones');
  const productNav = page.getByRole('navigation', { name: 'Paginación de productos para recepción' });
  const receiptNav = page.getByRole('navigation', { name: 'Paginación de recepciones', exact: true });
  await expect(productNav).toContainText('21 registros');
  const product = page.getByRole('group', { name: 'Artículo 1', exact: true }).getByRole('combobox', { name: 'Producto', exact: true });
  await product.selectOption({ label: 'Producto 001 (unidad)' });
  await productNav.getByRole('button', { name: 'Siguiente' }).click();
  await expect(productNav).toContainText('Página 2 de 2');
  await expect(product.locator('option:checked')).toHaveText('Producto 001 (unidad)');
  await page.getByPlaceholder('Nombre o SKU para recepción').fill('SKU-021');
  await expect(productNav).toContainText('1 registros');
  await expect(product.locator('option:checked')).toHaveText('Producto 001 (unidad)');
  await expect(product.locator('option').filter({ hasText: 'Producto 021' })).toHaveCount(1);
  await receiptNav.getByRole('button', { name: 'Siguiente' }).click();
  await expect(receiptNav).toContainText('Página 2 de 2');
  await expect(page.getByRole('cell', { name: 'REC-021', exact: true })).toBeVisible();
});
