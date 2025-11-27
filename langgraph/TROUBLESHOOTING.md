# Troubleshooting Guide

## Issue: 403 Access Denied when monitoring React app

### Problem
When trying to monitor `http://react-app:5173` from changedetection.io web UI (localhost:5000), you get:
```
Error - 403 (Access denied) received
```

### Root Causes

1. **Network Access Issue**: changedetection.io container can't reach react-app container
2. **Browser Access Issue**: The Playwright browser (sockpuppetbrowser) can't access react-app
3. **URL Validation**: changedetection.io might be blocking internal Docker hostnames

### Solutions

#### Solution 1: Use API Instead of Web UI (Recommended)

**Don't create the watch manually in the web UI.** Use the LangGraph workflow which creates it via API:

1. Open LangGraph UI: http://localhost:8501
2. Click "Run Once" button
3. The workflow will automatically create the watch with correct settings

The API bypasses web UI restrictions and works directly.

#### Solution 2: Check Network Connectivity

Verify containers can communicate:

```bash
# Check if changedetection can reach react-app
docker-compose exec changedetection ping -c 2 react-app

# Check if react-app is listening
docker-compose exec changedetection curl -v http://react-app:5173
```

#### Solution 3: Use Host Network (Not Recommended)

If internal Docker networking doesn't work, you can expose react-app on host network:

```yaml
# In docker-compose.yml, change react-app ports:
ports:
  - "5173:5173"  # Remove 127.0.0.1 restriction
```

Then use `http://localhost:5173` from changedetection.io web UI.

**Note**: This exposes the app to your network, use with caution.

#### Solution 4: Check Browser Service

The Playwright browser (sockpuppetbrowser) needs to access react-app:

```bash
# Check browser service logs
docker-compose logs browser-sockpuppet-chrome

# Verify browser can access react-app
docker-compose exec browser-sockpuppet-chrome curl http://react-app:5173
```

### Why `localhost:5173` Doesn't Work

When changedetection.io (running in Docker) tries to access `http://localhost:5173`:
- `localhost` inside the container = the container itself
- NOT your host machine's localhost
- Result: `ERR_CONNECTION_REFUSED`

**Always use Docker network hostnames** (`react-app:5173`) when accessing from within Docker containers.

### Best Practice

**Use the LangGraph API workflow** - it handles all the configuration automatically:
- Creates watch with correct settings
- Uses proper Docker network URLs
- Configures Playwright mode
- Sets up CSS selectors
- Handles all the complexity

Just use the Streamlit UI at http://localhost:8501 and click "Run Once"!

