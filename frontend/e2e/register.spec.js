const { test, expect } = require('@playwright/test');

test.describe('User Registration', () => {
  const BASE_URL = 'https://chatbot.example.com';

  test('should allow a user to register successfully with a valid password', async ({ page }) => {
    await page.goto(`${BASE_URL}/register`);

    // Fill out the form with valid data
    await page.fill('#tenantName', 'Playwright Test Corp');
    
    // Generate a unique email for each test run to ensure idempotency
    const uniqueEmail = `testuser-${Date.now()}@playwright.test`;
    await page.fill('#email', uniqueEmail);
    
    // Use a password that meets the frontend validation criteria
    const validPassword = 'Password123!';
    await page.fill('#password', validPassword);
    await page.fill('#confirmPassword', validPassword);

    // Click the register button
    await page.click('button[type="submit"]');

    // Wait for the success message to appear
    const successSnackbar = page.locator('.MuiSnackbar-root .MuiSnackbarContent-message');
    await expect(successSnackbar).toHaveText('¡Registro exitoso! Redirigiendo al inicio de sesión...');

    // Wait for the redirection to the login page to complete
    await page.waitForURL(`${BASE_URL}/login`, { timeout: 5000 });

    // Verify that the current URL is the login page
    await expect(page).toHaveURL(`${BASE_URL}/login`);
  });

  test('should display an error for a password that does not meet requirements', async ({ page }) => {
    await page.goto(`${BASE_URL}/register`);

    await page.fill('#tenantName', 'Invalid Password Test');
    await page.fill('#email', `invalid-password-${Date.now()}@playwright.test`);
    
    // Use an invalid password
    await page.fill('#password', 'weak');
    await page.fill('#confirmPassword', 'weak');

    await page.click('button[type="submit"]');

    // Expect the specific password requirement error message to be displayed
    const errorMessage = page.locator('.MuiAlert-message');
    await expect(errorMessage).toContainText('La contraseña debe tener entre 8 y 12 caracteres, contener al menos una letra mayúscula, un número y un carácter especial.');
  });

  test('should display an error for mismatched passwords', async ({ page }) => {
    await page.goto(`${BASE_URL}/register`);

    await page.fill('#tenantName', 'Mismatch Test');
    await page.fill('#email', `mismatch-${Date.now()}@playwright.test`);
    await page.fill('#password', 'Password123!');
    await page.fill('#confirmPassword', 'Password123$');

    await page.click('button[type="submit"]');

    // Expect the password mismatch error message
    const errorMessage = page.locator('.MuiAlert-message');
    await expect(errorMessage).toContainText('Las contraseñas no coinciden.');
  });
});