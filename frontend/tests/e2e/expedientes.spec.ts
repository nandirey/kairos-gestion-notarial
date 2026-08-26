import { test, expect } from '@playwright/test';

test.describe('Flujo Completo: Cliente → Expediente → Tareas', () => {
  test('Crear cliente y expediente', async ({ page }) => {
    // 1. Login
    await page.goto('/login');
    await page.fill('input[type="email"]', 'admin@kairos.com');
    await page.fill('input[type="password"]', 'admin');
    await page.click('button[type="submit"]');

    // Esperar redirección al dashboard
    await expect(page).toHaveURL('/dashboard');

    // 2. Ir a Clientes
    await page.click('text=Clientes');
    await expect(page).toHaveURL('/clientes');

    // 3. Crear cliente
    await page.click('text=Nuevo Cliente');
    
    // Llenar formulario
    await page.fill('input[name="nombre"]', 'Prueba');
    await page.fill('input[name="apellido"]', 'E2E');
    await page.fill('input[name="numero_documento"]', '12345678');
    await page.fill('input[name="email"]', 'test@e2e.com');
    await page.click('button:has-text("Crear Cliente")');

    // Verificar que el cliente aparece en la tabla
    await expect(page.locator('text=Prueba E2E')).toBeVisible();

    // 4. Ir a Nuevo Expediente
    await page.click('text=Expedientes');
    await page.click('text=Nuevo Expediente');

    // 5. Seleccionar tipo de trámite
    await page.click('text=Compraventa');
    await page.click('button:has-text("Siguiente")');

    // 6. Buscar y seleccionar cliente
    await page.fill('input[placeholder*="Buscar cliente"]', 'Prueba');
    await page.click('text=Prueba E2E');

    // 7. Completar datos
    await page.fill('input[name="titulo"]', 'Compraventa E2E');
    await page.click('button:has-text("Siguiente")');

    // 8. Confirmar y crear
    await page.click('button:has-text("Crear Expediente")');

    // 9. Verificar redirección al detalle
    await expect(page).toHaveURL(/\/expedientes\/.+/);

    // 10. Verificar que las tareas aparecen
    await expect(page.locator('text=Tareas Pendientes')).toBeVisible();
    await expect(page.locator('.task-item')).toBeVisible();

    // 11. Verificar Workflow Visualizer
    await expect(page.locator('.workflow-visualizer')).toBeVisible();
  });
});
