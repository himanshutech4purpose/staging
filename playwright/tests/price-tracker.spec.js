import { test, expect } from '@playwright/test';

test.describe('Price Tracker App', () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to the app
    await page.goto('/');
    // Wait for the page to load
    await page.waitForLoadState('networkidle');
  });

  test('should load the page successfully', async ({ page }) => {
    // Check that the page title or main heading is visible
    await expect(page.locator('h1')).toContainText('Price Tracker');
  });

  test('should display all required UI elements', async ({ page }) => {
    // Check main heading
    await expect(page.locator('h1')).toContainText('Price Tracker');
    
    // Check item name
    await expect(page.locator('h2')).toContainText('Dummy Item');
    
    // Check price label and value
    await expect(page.locator('.price-label')).toContainText('Price:');
    await expect(page.locator('.price-value')).toBeVisible();
    
    // Check last update time
    await expect(page.locator('.last-update')).toContainText('Last updated:');
    
    // Check formula information
    await expect(page.locator('.formula')).toBeVisible();
    await expect(page.locator('.formula')).toContainText('Formula:');
    await expect(page.locator('.formula')).toContainText('Current minute:');
    await expect(page.locator('.formula')).toContainText('Calculation:');
  });

  test('should display price in correct format', async ({ page }) => {
    // Get the price value
    const priceText = await page.locator('.price-value').textContent();
    
    // Price should start with $ and be a number
    expect(priceText).toMatch(/^\$\d+$/);
    
    // Extract the numeric value
    const priceValue = parseInt(priceText.replace('$', ''));
    
    // Price should be a positive number
    expect(priceValue).toBeGreaterThan(0);
    
    // Price should be a multiple of 5 (based on the formula)
    expect(priceValue % 5).toBe(0);
  });

  test('should calculate price correctly based on current minute', async ({ page }) => {
    // Get current minute from the page
    const currentMinuteText = await page.locator('.formula').textContent();
    const minuteMatch = currentMinuteText.match(/Current minute: (\d+)/);
    expect(minuteMatch).not.toBeNull();
    
    const currentMinute = parseInt(minuteMatch[1]);
    expect(currentMinute).toBeGreaterThanOrEqual(0);
    expect(currentMinute).toBeLessThan(60);
    
    // Calculate expected price: ((x // 5) + 1) * 5
    const expectedPrice = ((Math.floor(currentMinute / 5)) + 1) * 5;
    
    // Get displayed price
    const priceText = await page.locator('.price-value').textContent();
    const displayedPrice = parseInt(priceText.replace('$', ''));
    
    // Verify the price matches the expected calculation
    expect(displayedPrice).toBe(expectedPrice);
  });

  test('should display correct formula calculation', async ({ page }) => {
    // Get the formula text
    const formulaText = await page.locator('.formula').textContent();
    
    // Extract current minute from the formula
    const minuteMatch = formulaText.match(/Current minute: (\d+)/);
    expect(minuteMatch).not.toBeNull();
    const currentMinute = parseInt(minuteMatch[1]);
    
    // Extract displayed price
    const priceText = await page.locator('.price-value').textContent();
    const displayedPrice = parseInt(priceText.replace('$', ''));
    
    // Calculate expected price
    const expectedPrice = ((Math.floor(currentMinute / 5)) + 1) * 5;
    
    // Verify the calculation text shows the correct result
    const calculationMatch = formulaText.match(/Calculation: .* = (\d+)/);
    expect(calculationMatch).not.toBeNull();
    const calculatedPrice = parseInt(calculationMatch[1]);
    
    expect(calculatedPrice).toBe(expectedPrice);
    expect(calculatedPrice).toBe(displayedPrice);
  });

  test('should display last update time', async ({ page }) => {
    // Check that last update time is displayed
    const lastUpdateText = await page.locator('.last-update').textContent();
    
    // Should contain "Last updated:" and a time
    expect(lastUpdateText).toContain('Last updated:');
    
    // Extract time (format: HH:MM:SS AM/PM)
    const timeMatch = lastUpdateText.match(/Last updated: (.+)/);
    expect(timeMatch).not.toBeNull();
    
    // Time should be in a valid format
    const timeString = timeMatch[1];
    expect(timeString).toMatch(/^\d{1,2}:\d{2}:\d{2}\s(AM|PM)$/);
  });

  test('should have correct price range', async ({ page }) => {
    // Get the price value
    const priceText = await page.locator('.price-value').textContent();
    const priceValue = parseInt(priceText.replace('$', ''));
    
    // Based on the formula ((x // 5) + 1) * 5:
    // - Minimum: when minute is 0-4, price = 5
    // - Maximum: when minute is 55-59, price = 60
    expect(priceValue).toBeGreaterThanOrEqual(5);
    expect(priceValue).toBeLessThanOrEqual(60);
  });

  test('should update price after waiting', async ({ page }) => {
    // Increase timeout for this test since it waits 65 seconds
    test.setTimeout(90000); // 90 seconds total
    
    // Get initial price
    const initialPriceText = await page.locator('.price-value').textContent();
    const initialPrice = parseInt(initialPriceText.replace('$', ''));
    
    // Get initial last update time
    const initialUpdateText = await page.locator('.last-update').textContent();
    
    // Wait for 2 minutes to ensure we catch a price update
    // (Price updates every minute, but only changes every 5 minutes)
    // Note: This test might be flaky if run exactly at minute boundaries
    await page.waitForTimeout(65000); // Wait 65 seconds
    
    // Refresh the page to see updated values
    await page.reload();
    await page.waitForLoadState('networkidle');
    
    // Get new price
    const newPriceText = await page.locator('.price-value').textContent();
    const newPrice = parseInt(newPriceText.replace('$', ''));
    
    // Get new last update time
    const newUpdateText = await page.locator('.last-update').textContent();
    
    // At least the update time should have changed
    expect(newUpdateText).not.toBe(initialUpdateText);
    
    // Price might have changed if we crossed a 5-minute boundary
    // or stayed the same if we didn't
    expect([5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60]).toContain(newPrice);
  });

  test('should have responsive layout', async ({ page }) => {
    // Check that main container exists
    await expect(page.locator('.app')).toBeVisible();
    await expect(page.locator('.container')).toBeVisible();
    await expect(page.locator('.item-card')).toBeVisible();
    
    // Check that price display section exists
    await expect(page.locator('.price-display')).toBeVisible();
  });

  test('should verify price formula examples', async ({ page }) => {
    // Get current minute and price
    const formulaText = await page.locator('.formula').textContent();
    const minuteMatch = formulaText.match(/Current minute: (\d+)/);
    const currentMinute = parseInt(minuteMatch[1]);
    
    const priceText = await page.locator('.price-value').textContent();
    const displayedPrice = parseInt(priceText.replace('$', ''));
    
    // Verify formula for different minute ranges
    let expectedPrice;
    if (currentMinute >= 0 && currentMinute < 5) {
      expectedPrice = 5; // ((0 // 5) + 1) * 5 = 5
    } else if (currentMinute >= 5 && currentMinute < 10) {
      expectedPrice = 10; // ((5 // 5) + 1) * 5 = 10
    } else if (currentMinute >= 10 && currentMinute < 15) {
      expectedPrice = 15; // ((10 // 5) + 1) * 5 = 15
    } else if (currentMinute >= 15 && currentMinute < 20) {
      expectedPrice = 20; // ((15 // 5) + 1) * 5 = 20
    } else if (currentMinute >= 20 && currentMinute < 25) {
      expectedPrice = 25; // ((20 // 5) + 1) * 5 = 25
    } else if (currentMinute >= 25 && currentMinute < 30) {
      expectedPrice = 30; // ((25 // 5) + 1) * 5 = 30
    } else if (currentMinute >= 30 && currentMinute < 35) {
      expectedPrice = 35; // ((30 // 5) + 1) * 5 = 35
    } else if (currentMinute >= 35 && currentMinute < 40) {
      expectedPrice = 40; // ((35 // 5) + 1) * 5 = 40
    } else if (currentMinute >= 40 && currentMinute < 45) {
      expectedPrice = 45; // ((40 // 5) + 1) * 5 = 45
    } else if (currentMinute >= 45 && currentMinute < 50) {
      expectedPrice = 50; // ((45 // 5) + 1) * 5 = 50
    } else {
      expectedPrice = 55; // ((50 // 5) + 1) * 5 = 55 or ((55 // 5) + 1) * 5 = 60
      // Actually, for 50-54 it's 55, for 55-59 it's 60
      if (currentMinute >= 55) {
        expectedPrice = 60;
      }
    }
    
    expect(displayedPrice).toBe(expectedPrice);
  });
});

