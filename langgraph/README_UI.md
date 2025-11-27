# Streamlit UI for LangGraph Demo

## Overview

The LangGraph workflow now includes a **Streamlit web UI** for visualizing and demonstrating the scraper refactoring workflow. This replaces the command-line `demo.py` with an interactive, visual interface.

## Features

### 🎯 Interactive Dashboard
- Real-time workflow status monitoring
- Visual indicators for workflow states
- Metrics showing runs and changes detected

### 📊 Multiple Views
- **Overview Tab**: Complete workflow status and recent changes
- **Change Detection Tab**: Detailed before/after HTML comparison
- **Scraper Config Tab**: Current and updated scraper configurations
- **History Tab**: Timeline of all detected changes

### ⚙️ Controls
- Start/Stop monitoring
- Run workflow once (manual trigger)
- Configure monitor URL and API endpoints
- Adjustable check interval
- Clear history

### 📈 Visualizations
- Status badges with color coding
- HTML diff display
- JSON configuration viewers
- Validation results with extracted data
- Change history timeline

## Accessing the UI

### Using Docker Compose

1. Start all services:
   ```bash
   docker-compose up -d
   ```

2. Access the UI at:
   ```
   http://localhost:8501
   ```

### Running Locally

1. Install dependencies:
   ```bash
   cd langgraph
   pip install -r requirements.txt
   ```

2. Run Streamlit:
   ```bash
   streamlit run app.py
   ```

3. Access at `http://localhost:8501`

## UI Components

### Sidebar Controls
- **Monitor URL**: URL to monitor (default: `http://react-app:5173`)
- **API URL**: changedetection.io API endpoint (default: `http://changedetection:5000`)
- **Check Interval**: How often to check for changes (5-60 seconds)
- **Start/Stop**: Control monitoring
- **Run Once**: Manually trigger a workflow step
- **Clear History**: Reset history and counters

### Main Dashboard

#### Status Section
- Current workflow status with color indicators
- Total runs counter
- Changes detected counter

#### Tabs

1. **Overview Tab**
   - Watch information (URL, UUID, timestamps)
   - Change detection summary
   - Validation results
   - Extracted data display

2. **Change Detection Tab**
   - Before/after HTML comparison
   - Change summary
   - DOM diff information

3. **Scraper Config Tab**
   - Current scraper configuration (JSON)
   - Updated scraper configuration (JSON)
   - Migration notes
   - Validation results

4. **History Tab**
   - Timeline of all detected changes
   - Expandable entries with full details
   - Validation status for each change

## Workflow States

The UI displays different states with visual indicators:

- 🟢 **Monitoring**: Actively watching for changes
- 🟡 **Change Detected**: A change was found
- 🔵 **Refactoring**: LLM is analyzing and updating scrapers
- 🟣 **Validating**: Testing updated scrapers
- ✅ **Completed**: Workflow finished successfully
- ❌ **Failed**: Error occurred

## Demo Flow

1. **Start Monitoring**: Click "Start Monitoring" in sidebar
2. **Watch Status**: See real-time status updates
3. **Wait for Change**: Price changes every 5 minutes
4. **View Change**: When change detected, see:
   - Change summary
   - Before/after HTML
   - Updated scraper config
   - Validation results
5. **Check History**: View all past changes in History tab

## Configuration

### Environment Variables

Set these in `docker-compose.yml` or as environment variables:

- `MONITOR_URL`: URL to monitor (default: `http://react-app:5173`)
- `CHANGEDETECTION_API_URL`: API endpoint (default: `http://changedetection:5000`)
- `CHANGEDETECTION_API_KEY`: Optional API key
- `OPENAI_API_KEY`: Optional for LLM refactoring

### UI Settings

All settings can be adjusted in the sidebar:
- URLs can be changed without restarting
- Check interval can be adjusted on the fly
- Monitoring can be started/stopped anytime

## Troubleshooting

### UI Not Loading

1. Check if service is running:
   ```bash
   docker-compose ps langgraph
   ```

2. Check logs:
   ```bash
   docker-compose logs langgraph
   ```

3. Verify port 8501 is accessible:
   ```bash
   curl http://localhost:8501
   ```

### Auto-Refresh Not Working

- Streamlit auto-refreshes when monitoring is active
- If stuck, click "Run Once" to manually trigger
- Check browser console for errors

### No Changes Detected

- Verify React app is running: `http://localhost:5173`
- Check changedetection.io is working: `http://localhost:5000`
- Ensure watch was created (check Watch Information in Overview)

## Comparison: CLI vs UI

| Feature | CLI (demo.py) | UI (app.py) |
|---------|---------------|-------------|
| Visual Status | ❌ Text only | ✅ Visual indicators |
| Real-time Updates | ⚠️ Manual refresh | ✅ Auto-refresh |
| History View | ❌ Last run only | ✅ Full timeline |
| HTML Comparison | ❌ Console output | ✅ Side-by-side |
| Configuration | ⚠️ Command args | ✅ Interactive form |
| Demo Friendly | ⚠️ Technical | ✅ Manager-friendly |

## Next Steps

The UI can be enhanced with:
- Charts/graphs for change frequency
- Export functionality (JSON/CSV)
- Webhook notifications
- Multi-watch support
- Real-time WebSocket updates

