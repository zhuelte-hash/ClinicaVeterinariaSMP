import { expect, test } from '@playwright/test';

test.beforeEach(async ({ page }) => {
  await page.route('http://localhost:8000/**', route => {
    const path = new URL(route.request().url()).pathname;
    if (path === '/publico/institucional') {
      return route.fulfill({ json: { horarios: [], excepciones: [], galeria: [] } });
    }
    if (path === '/catalogo/productos') {
      return route.fulfill({ json: [1, 2, 3].map(id => ({
        id, nombre: 'Alimento completo para perros de todas las razas',
        categoria_nombre: 'Alimentos', precio_venta: '55.00', stock_actual: 10,
        imagen_url: '/catalogo/producto-sin-foto.svg', descripcion: 'Alimentación diaria',
        especies: ['Perro'],
      })) });
    }
    return route.fulfill({ json: [] });
  });
});

for (const width of [320, 390, 768, 1024, 1440, 1536]) {
  test(`páginas públicas sin desbordamiento a ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    for (const path of ['/inicio', '/servicios', '/productos', '/farmacia', '/contacto', '/blog', '/carrito', '/reservar-cita']) {
      await page.goto(path);
      await expect(page.locator('h1').first()).toBeVisible();
      await expect.poll(() => page.evaluate(() =>
        document.documentElement.scrollWidth - document.documentElement.clientWidth,
      ), { message: `${path} no debe tener desplazamiento horizontal a ${width}px` }).toBeLessThanOrEqual(1);
    }
  });
}

test('el menú móvil permite navegar y se cierra con Escape', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/inicio');
  await expect(page.locator('.brand-name')).toBeVisible();
  await page.getByRole('button', { name: 'Abrir menú de navegación', exact: true }).click();
  const navigation = page.getByRole('navigation', { name: 'Navegación móvil', exact: true });
  await expect(navigation).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(navigation).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Abrir menú de navegación', exact: true })).toBeFocused();
  await page.getByRole('button', { name: 'Abrir menú de navegación', exact: true }).click();
  await navigation.getByRole('link', { name: 'Productos', exact: true }).click();
  await expect(page).toHaveURL(/\/productos$/);
  await expect(navigation).toHaveCount(0);
});

test('la cabecera sigue accesible al desplazarse y el carrito cabe en celular', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 700 });
  await page.goto('/inicio');
  await page.evaluate(() => window.scrollTo(0, 1000));
  const cart = page.getByRole('button', { name: 'Abrir carrito de compras', exact: true });
  await expect(cart).toBeInViewport();
  await cart.click();
  const drawer = page.getByRole('dialog', { name: /Carrito de compra/ });
  await expect(drawer).toBeVisible();
  const bounds = await drawer.boundingBox();
  expect(bounds!.width).toBeLessThanOrEqual(320.01);
  await page.getByRole('button', { name: 'Cerrar carrito', exact: true }).click();
  await expect(drawer).toHaveCount(0);
});
