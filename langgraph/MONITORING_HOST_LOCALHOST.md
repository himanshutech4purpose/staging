# Monitoring Host Machine's localhost from changedetection.io

## Problem

When changedetection.io runs in Docker, `localhost` inside the container refers to the container itself, not your host machine. So `http://localhost:5173` won't work.

## Solution

We've configured Docker to allow access to the host machine using `host.docker.internal`.

## How to Monitor Host Machine URLs

### Option 1: Use `host.docker.internal` (Recommended)

In changedetection.io web UI (localhost:5000), use:

- **For localhost:5173**: `http://host.docker.internal:5173`
- **For localhost:3000**: `http://host.docker.internal:3000`
- **For any other port**: `http://host.docker.internal:PORT`

### Option 2: Use LangGraph Workflow (Automatic)

The LangGraph workflow automatically converts `localhost` URLs:

1. **Port 5173** → Converts to `http://react-app:5173` (Docker network)
2. **Other ports** → Converts to `http://host.docker.internal:PORT` (host machine)

Just enter `http://localhost:5173` or `http://localhost:3000` in the LangGraph UI, and it will handle the conversion automatically.

## Configuration

The `docker-compose.yml` now includes:

```yaml
extra_hosts:
  - "host.docker.internal:host-gateway"
```

This allows containers to access the host machine using `host.docker.internal`.

## Testing

### Quick Test Script (Recommended)

Use the provided test script:

```bash
# Test from langgraph container (has all dependencies)
docker-compose exec langgraph python test_host_access.py

# Or test from changedetection container
docker-compose exec changedetection python /path/to/test_host_access.py
```

### Manual Testing

The containers don't have `curl` or `ping`, but you can test using Python:

```bash
# Test HTTP access using Python
docker-compose exec changedetection python -c "import requests; print(requests.get('http://host.docker.internal:5173', timeout=5).status_code)"

# Or test from langgraph container (has requests)
docker-compose exec langgraph python -c "import requests; r = requests.get('http://host.docker.internal:5173', timeout=5); print(f'Status: {r.status_code}')"
```

### Test from Host Machine

First, verify your app is accessible locally:

```bash
# Test if your app is accessible from host
curl http://localhost:5173
curl http://localhost:3000
```

Then test if Docker can reach it using a temporary container:

```bash
# Test with a temporary Python container
docker run --rm --add-host=host.docker.internal:host-gateway python:3.11-slim python -c "import requests; print(requests.get('http://host.docker.internal:5173', timeout=5).status_code)"
```

## Examples

### Monitoring localhost:5173 (React app in Docker)

**In changedetection.io web UI:**
- Use: `http://react-app:5173` (Docker network - recommended)
- Or: `http://host.docker.internal:5173` (if app is on host)

**In LangGraph UI:**
- Enter: `http://localhost:5173` (auto-converts to `react-app:5173`)

### Monitoring localhost:3000 (App on host machine)

**In changedetection.io web UI:**
- Use: `http://host.docker.internal:3000`

**In LangGraph UI:**
- Enter: `http://localhost:3000` (auto-converts to `host.docker.internal:3000`)

## Troubleshooting

### If `host.docker.internal` doesn't work:

1. **Check Docker version**: Requires Docker 20.10+ or Docker Compose v2.1+
2. **Linux users**: May need to add manually:
   ```yaml
   extra_hosts:
     - "host.docker.internal:172.17.0.1"  # Docker bridge gateway
   ```
3. **Alternative**: Use your host machine's IP address:
   ```bash
   # Find your host IP
   ip addr show docker0 | grep inet
   # Then use: http://172.17.0.1:5173
   ```

### Verify it works:

**Option 1: Use test script (easiest)**
```bash
docker-compose exec langgraph python test_host_access.py
```

**Option 2: Manual Python commands**
```bash
# Test HTTP access using Python
docker-compose exec changedetection python -c "import requests; r = requests.get('http://host.docker.internal:5173', timeout=5); print(f'Status: {r.status_code}, Content length: {len(r.text)}')"

# Or test from langgraph container
docker-compose exec langgraph python -c "import requests; r = requests.get('http://host.docker.internal:3000', timeout=5); print(f'Status: {r.status_code}')"

# Check if host.docker.internal resolves
docker-compose exec changedetection python -c "import socket; print(socket.gethostbyname('host.docker.internal'))"
```

**Option 3: Test via changedetection.io UI**
1. Open http://localhost:5000
2. Try creating a watch with `http://host.docker.internal:5173` or `http://host.docker.internal:3000`
3. Click "Recheck" and see if it works

## Understanding Test Results

### ✅ Success Indicators:
- **Status 200**: Perfect! Service is accessible
- **Status 403**: Connection works, but access is denied (may need CORS/config changes)
- **Status 404**: Service is accessible but path doesn't exist

### ❌ Failure Indicators:
- **Connection refused**: Service not running or port not accessible
- **Connection timeout**: Firewall blocking or service not responding

### Common Issues:

**403 Forbidden (like you're seeing):**
- Connection works (`host.docker.internal` resolves correctly)
- But the service is blocking access
- **Solution**: Check service configuration (CORS, allowed origins, etc.)
- For Vite/React: Already configured with `cors: true` in `vite.config.js`

**Connection Refused (port 3000):**
- Nothing running on that port
- **Solution**: Start your app on port 3000 first

## Understanding Your Test Results

Based on your test output:

### ✅ What's Working:
- **host.docker.internal resolves**: `192.168.65.2` ✅
- **Port 5173 accessible**: Returns 403 (connection works, but access denied)
- **Port 3000**: Connection refused (nothing running - this is expected if you don't have an app on port 3000)

### ⚠️ About 403 Errors:

**403 Forbidden means:**
- ✅ Connection is working (`host.docker.internal` resolves correctly)
- ✅ Network path is open
- ❌ But the service is blocking access

**For Vite/React apps:**
- The 403 might be from Vite's dev server blocking certain requests
- **Solution**: Updated `vite.config.js` to enable CORS
- **Restart required**: `docker-compose restart react-app`

**For changedetection.io:**
- 403 from changedetection.io usually means it can reach the URL but gets blocked
- This is often okay - changedetection.io will still monitor it via Playwright
- Playwright (browser) requests are less likely to be blocked than simple HTTP requests

### Testing After Fix:

```bash
# Restart React app with new CORS settings
docker-compose restart react-app

# Test again
docker-compose exec langgraph python test_host_access.py
```

## Summary

- **Docker services** (react-app): Use Docker hostname (`react-app:5173`)
- **Host machine apps** (localhost:3000): Use `host.docker.internal:3000` (if running)
- **LangGraph workflow**: Automatically handles conversion
- **changedetection.io web UI**: Use `host.docker.internal:PORT` for host apps
- **403 errors**: Connection works, service may need CORS/config changes (Vite config updated)
- **Connection refused**: Service not running on that port (expected for port 3000 if nothing is running)
- **403 errors**: Connection works, but service may need CORS/config changes

