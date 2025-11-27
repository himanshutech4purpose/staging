# Price Tracker React App

Single page React app where the dummy price keeps changing every 5 minutes.

## Price Formula

Price is calculated as: `((x // 5) + 1) * 5` where x is the current minute

**Examples:** 
- Minutes 0-4: `((0 // 5) + 1) * 5 = 5`
- Minutes 5-9: `((5 // 5) + 1) * 5 = 10`
- Minutes 10-14: `((10 // 5) + 1) * 5 = 15`
- Minutes 15-19: `((15 // 5) + 1) * 5 = 20`

## Setup

### Using Docker Compose (Recommended)

The React app is configured to run in Docker Compose alongside changedetection.io:

1. From the project root, start all services:
```bash
docker-compose up -d
```

2. The React app will be available at:
   - **From host machine:** http://localhost:5173/
   - **From changedetection.io container:** http://react-app:5173/

3. To view logs:
```bash
docker-compose logs -f react-app
```

4. To stop:
```bash
docker-compose down
```

### Local Development (Without Docker)

1. Install dependencies:
```bash
npm install
```

2. Run the development server:
```bash
npm run dev
```

3. Build for production:
```bash
npm run build
```

## How It Works

The app displays a dummy item with a price that automatically updates based on the current time's minute value. The price changes every 5 minutes (at minutes 0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55) according to the formula.

The app checks for price updates every minute to ensure it catches the 5-minute interval changes.