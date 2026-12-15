import { expect, test } from '@playwright/test';

test('el formulario impide enviar credenciales incompletas', async ({ page }) => {
  let attempts = 0;
  await page.route('http://localhost:8000/**', route => {
    if (new URL(route.request().url()).pathname === '/auth/login') attempts++;
    return route.fulfill({ json: [] });
  });
  await page.goto('/login');
  const submit = page.getByRole('button', { name: 'Iniciar sesión', exact: true });
  await expect(submit).toBeDisabled();
  await page.getByLabel('Correo electrónico', { exact: true }).fill('correo-invalido');
  await page.getByLabel('Contraseña', { exact: true }).fill('ClavePrueba123');
  await expect(submit).toBeDisabled();
  await page.getByLabel('Correo electrónico', { exact: true }).fill('cliente@example.com');
  await expect(submit).toBeEnabled();
  expect(attempts).toBe(0);
});

for (const status of [401, 423]) {
  test(`login muestra el rechazo HTTP ${status} y permite reintentar`, async ({ page }) => {
    await page.route('http://localhost:8000/**', route => route.fulfill({
      status: new URL(route.request().url()).pathname === '/auth/login' ? status : 200,
      json: { detail: 'Acceso rechazado' },
    }));
    await page.goto('/login');
    await page.getByLabel('Correo electrónico', { exact: true }).fill('cliente@example.com');
    await page.getByLabel('Contraseña', { exact: true }).fill('ClavePrueba123');
    await page.getByRole('button', { name: 'Iniciar sesión', exact: true }).click();
    await expect(page.getByRole('alert')).toContainText(status === 401 ? 'incorrectos' : 'bloqueada temporalmente');
    await expect(page.getByRole('button', { name: 'Iniciar sesión', exact: true })).toBeEnabled();
    expect(await page.evaluate(() => localStorage.getItem('clinic_access_token'))).toBeNull();
  });
}

test('una sesión anónima no abre el panel administrativo', async ({ page }) => {
  await page.route('http://localhost:8000/**', route => route.fulfill({ json: [] }));
  await page.goto('/admin/productos');
  await expect(page.getByRole('dialog', { name: 'Iniciar sesión', exact: true })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Productos', exact: true })).toHaveCount(0);
});
