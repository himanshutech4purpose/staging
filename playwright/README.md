# Playwright Tests for Price Tracker App

This directory contains Playwright end-to-end tests for the React price tracker app running at http://localhost:5173/

## Setup

1. Install dependencies:
```bash
npm install
```

2. Install Playwright browsers:
```bash
npx playwright install
```

3. (Optional) Install system dependencies for all browsers:
```bash
sudo npx playwright install-deps
```

   Or install only for specific browsers:
   ```bash
   sudo npx playwright install-deps chromium firefox
   ```

   **Note:** WebKit is currently disabled in the config due to missing system dependencies. To enable WebKit, install its dependencies:
   ```bash
   sudo npx playwright install-deps webkit
   ```
   Then uncomment the WebKit project in `playwright.config.js`.

## Running Tests

Make sure the React app is running on http://localhost:5173/ before running tests.

### Run all tests:
```bash
npm test
```

### Run tests in UI mode (interactive):
```bash
npm run test:ui
```

### Run tests in headed mode (see browser):
```bash
npm run test:headed
```

### Run tests in debug mode:
```bash
npm run test:debug
```

### View test report:
```bash
npm run test:report
```

## Test Coverage

The test suite includes:

- ✅ Page load and basic UI elements
- ✅ Price display format and validation
- ✅ Price calculation formula verification
- ✅ Last update time display
- ✅ Price range validation (5-60)
- ✅ Formula calculation examples
- ✅ Responsive layout checks
- ✅ Price update behavior (with time-based testing)

## Test Structure

- `tests/price-tracker.spec.js` - Main test file with comprehensive test cases

## Notes

- The price formula is: `((x // 5) + 1) * 5` where x is the current minute
- Current price is 30 (when minute is 25-29)
- Price updates every minute but only changes every 5 minutes
- Tests run against http://localhost:5173/ (React app in react-app folder)