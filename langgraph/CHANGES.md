# Changes: Integration with changedetection.io API

## Summary

The LangGraph workflow has been refactored to use **changedetection.io REST API** instead of direct Playwright browser automation. This leverages changedetection.io's built-in change detection, snapshot management, and monitoring capabilities.

## Key Changes

### 1. Removed Direct Browser Automation
- ❌ **Removed**: Playwright for direct page fetching
- ✅ **Added**: changedetection.io API client (`ChangeDetectionClient`)
- ✅ **Result**: No need to manage browser instances or handle page rendering

### 2. API Integration
The workflow now uses changedetection.io's REST API:

- `POST /api/v1/watch` - Create a watch for monitoring
- `GET /api/v1/watch/{uuid}` - Get watch status and change timestamps
- `GET /api/v1/watch/{uuid}/history` - Get list of change timestamps
- `GET /api/v1/watch/{uuid}/snapshot/{timestamp}?html=true` - Get HTML snapshots

### 3. BeautifulSoup Usage
- **Kept**: BeautifulSoup is still used, but only for **parsing HTML snapshots** from changedetection.io
- **Removed**: BeautifulSoup for fetching pages (changedetection.io handles that)

### 4. Docker Network Integration
- ✅ Added `langgraph` service to `docker-compose.yml`
- ✅ Uses internal Docker network hostnames:
  - `http://changedetection:5000` for API
  - `http://react-app:5173` for monitoring
- ✅ All services communicate on the same Docker network

### 5. Environment Variables
New environment variables:
- `CHANGEDETECTION_API_URL` - API base URL (default: `http://changedetection:5000`)
- `CHANGEDETECTION_API_KEY` - Optional API key for authentication
- `MONITOR_URL` - URL to monitor (default: `http://react-app:5173`)

## Benefits

1. **Separation of Concerns**: changedetection.io handles monitoring, LangGraph handles refactoring
2. **Better Change Detection**: Leverages changedetection.io's proven change detection algorithms
3. **Snapshot Management**: Automatic storage and retrieval of HTML snapshots
4. **No Browser Management**: No need to install/configure Playwright browsers
5. **Scalability**: changedetection.io can monitor multiple URLs efficiently
6. **Docker Integration**: Everything runs in the same Docker network

## Migration Notes

### For Local Development
If running outside Docker, update URLs:
```bash
export MONITOR_URL=http://localhost:5173
export CHANGEDETECTION_API_URL=http://localhost:5000
```

### For Docker
Everything works automatically with default settings:
```bash
docker-compose up -d
```

## Files Changed

- `workflow.py` - Complete rewrite to use changedetection.io API
- `demo.py` - Updated to support API URL parameter
- `requirements.txt` - Removed Playwright, kept BeautifulSoup
- `docker-compose.yml` - Added langgraph service
- `Dockerfile` - New file for langgraph container
- `README.md` - Updated documentation

## API Key Setup

Get your changedetection.io API key:
1. Start changedetection.io: `docker-compose up -d changedetection`
2. Open http://localhost:5000
3. Go to Settings > API
4. Copy the API key
5. Set environment variable: `export CHANGEDETECTION_API_KEY="your-key"`

**Note**: API key is optional if changedetection.io runs without authentication.

