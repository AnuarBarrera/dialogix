import { test, expect } from '@playwright/test';

test.describe('Authentication and Navigation', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:3000');
  });

  test('should show login/register when logged out', async ({ page }) => {
    await expect(page.locator('button:has-text("Login")')).toBeVisible();
    await expect(page.locator('button:has-text("Register")')).toBeVisible();
    await expect(page.locator('button:has-text("Dashboard")')).toBeHidden();
    await expect(page.locator('button:has-text("Settings")')).toBeHidden();
    await expect(page.locator('button:has-text("Logout")')).toBeHidden();
  });

  test('should show dashboard/settings/logout when logged in', async ({ page }) => {
    // First, register a user if not already done (for a clean test run)
    await page.goto('http://localhost:3000/register');
    const email = `testuser-${Date.now()}@example.com`;
    await page.fill('#tenantName', 'TestUserLoggedIn');
    await page.fill('#email', email);
    await page.fill('#password', 'password123');
    await page.fill('#confirmPassword', 'password123');
    await Promise.all([
      page.waitForResponse(response => response.url().includes('/api/v1/tenants/register/')),
      page.click('button[type="submit"]'),
    ]);
    await expect(page).toHaveURL('http://localhost:3000/login');

    // Now, log in
    await page.fill('#email', email);
    await page.fill('#password', 'password123');
    await Promise.all([
      page.waitForResponse(response => response.url().includes('/api/v1/token/')),
      page.click('button[type="submit"]'),
    ]);
    await expect(page).toHaveURL('http://localhost:3000/dashboard');

    // Verify navigation links
    await expect(page.locator('button:has-text("Login")')).toBeHidden();
    await expect(page.locator('button:has-text("Register")')).toBeHidden();
    await expect(page.locator('button:has-text("Dashboard")')).toBeVisible();
    await expect(page.locator('button:has-text("Settings")')).toBeVisible();
    await expect(page.locator('button:has-text("Logout")')).toBeVisible();

    // Test logout
    await page.click('button:has-text("Logout")');
    await expect(page.locator('button:has-text("Login")')).toBeVisible();
    await expect(page.locator('button:has-text("Register")')).toBeVisible();
    await expect(page.locator('button:has-text("Dashboard")')).toBeHidden();
    await expect(page.locator('button:has-text("Settings")')).toBeHidden();
    await expect(page.locator('button:has-text("Logout")')).toBeHidden();
  });
});

test.describe('Dashboard and Settings Functionality', () => {
  let userEmail;

  test.beforeEach(async ({ page }) => {
    // Register and login a user before each test in this describe block
    await page.goto('http://localhost:3000/register');
    userEmail = `testuser-${Date.now()}@example.com`;
    await page.fill('#tenantName', 'DashboardTestUser');
    await page.fill('#email', userEmail);
    await page.fill('#password', 'password123');
    await page.fill('#confirmPassword', 'password123');
    await Promise.all([
      page.waitForResponse(response => response.url().includes('/api/v1/tenants/register/')),
      page.click('button[type="submit"]'),
    ]);
    await expect(page).toHaveURL('http://localhost:3000/login');

    await page.fill('#email', userEmail);
    await page.fill('#password', 'password123');
    await Promise.all([
      page.waitForResponse(response => response.url().includes('/api/v1/token/')),
      page.click('button[type="submit"]'),
    ]);
    await expect(page).toHaveURL('http://localhost:3000/dashboard');
  });

  test('should display tenant data on dashboard', async ({ page }) => {
    await expect(page.locator('h4:has-text("Welcome, DashboardTestUser!")')).toBeVisible();
    await expect(page.locator('p:has-text("Your current plan: FREE")')).toBeVisible();
  });

  test('should display settings tabs and content', async ({ page }) => {
    await page.click('button:has-text("Settings")');
    await expect(page).toHaveURL('http://localhost:3000/settings');

    // Verify tabs are visible
    await expect(page.locator('button:has-text("Channels")')).toBeVisible();
    await expect(page.locator('button:has-text("AI Models")')).toBeVisible();
    await expect(page.locator('button:has-text("Routing Rules")')).toBeVisible();

    // Verify default tab content (Channels)
    await expect(page.locator('h6:has-text("Channel Settings")')).toBeVisible();
    await expect(page.locator('p:has-text("No channels configured.")')).toBeVisible();

    // Click AI Models tab and verify content
    await page.click('button:has-text("AI Models")');
    await expect(page.locator('h6:has-text("AI Model Settings")')).toBeVisible();
    await expect(page.locator('label:has-text("AI Model Name")')).toBeVisible();
    await expect(page.locator('label:has-text("AI Temperature")')).toBeVisible();

    // Click Routing Rules tab and verify content
    await page.click('button:has-text("Routing Rules")');
    await expect(page.locator('h6:has-text("Routing Rules Settings")')).toBeVisible();
    await expect(page.locator('p:has-text("No routing rules configured.")')).toBeVisible();
  });

  test('should allow updating AI settings', async ({ page }) => {
    await page.click('button:has-text("Settings")');
    await page.click('button:has-text("AI Models")');

    await page.fill('#aiModelName', 'new-model-test');
    await page.fill('#aiTemperature', '0.7');

    // Wait for the PATCH request to complete
    const [response] = await Promise.all([
      page.waitForResponse(response => response.url().includes('/api/v1/tenants/') && response.request().method() === 'PATCH'),
      page.click('button:has-text("Save AI Settings")'),
    ]);

    expect(response.status()).toBe(204); // Expect a 204 No Content for successful update

    // Verify alert message
    await expect(page.locator('.MuiAlert-message')).toContainText('AI Settings updated successfully!');

    // Reload the page and check if settings persist (more robust)
    await page.reload();
    await page.click('button:has-text("Settings")');
    await page.click('button:has-text("AI Models")');
    await expect(page.locator('#aiModelName')).toHaveValue('new-model-test');
    await expect(page.locator('#aiTemperature')).toHaveValue('0.7');
  });
});