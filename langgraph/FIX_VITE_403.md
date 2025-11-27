# Fixing Vite 403 "Blocked request. This host is not allowed" Error

## Problem

When accessing `http://host.docker.internal:5173` or `http://react-app:5173` from Docker containers, you get:

```
Blocked request. This host ("host.docker.internal") is not allowed.
To allow this host, add "host.docker.internal" to `server.allowedHosts`
```

## Solution

Vite 5 has host checking enabled by default. We need to configure it to allow Docker container access.

### Changes Made

1. **Updated `vite.config.js`**:
   - Changed `host: '0.0.0.0'` to `host: true` (allows all hosts)
   - This disables Vite's host checking

2. **Updated `package.json`**:
   - Added `--host 0.0.0.0` to dev script

3. **Updated `Dockerfile`**:
   - Changed to use `--host true` flag

### Apply the Fix

1. **Restart the React app**:
   ```bash
   docker-compose restart react-app
   ```

2. **Verify it works**:
   ```bash
   docker-compose exec langgraph python test_host_access.py
   ```

   Should now show `Status: 200` instead of `Status: 403`

### Alternative: If Still Getting 403

If you still get 403 after restarting, try:

1. **Rebuild the container**:
   ```bash
   docker-compose build react-app
   docker-compose up -d react-app
   ```

2. **Check Vite logs**:
   ```bash
   docker-compose logs react-app
   ```

3. **Verify config is loaded**:
   ```bash
   docker-compose exec react-app cat vite.config.js
   ```

## Why This Works

- `host: true` in Vite config tells Vite to listen on all interfaces AND disable host checking
- This allows Docker containers to access the dev server
- `--host true` flag in the command line does the same thing

## Security Note

This configuration disables host checking, which is fine for development but should be restricted in production. For production, use proper `allowedHosts` configuration.

