# LangGraph Scraper Refactoring Workflow

This implements an **agentic workflow** that automatically monitors web pages, detects changes, and refactors scrapers using LLM agents. This is a demo implementation based on the PRD requirements.

## Overview

The workflow demonstrates:

1. **Monitor & Detect Changes**: Uses **changedetection.io API** to monitor the React app and detects when the price changes
2. **Change Analysis**: Analyzes DOM differences from changedetection.io snapshots and creates a summary
3. **LLM Refactor Agent**: Uses GPT to analyze changes and update CSS selectors if needed
4. **Validation**: Tests the updated scraper against the HTML snapshots
5. **Reporting**: Generates a summary report of changes and refactoring

**Key Integration**: This workflow uses changedetection.io's REST API instead of direct browser automation, leveraging its built-in change detection, snapshot management, and monitoring capabilities.

## Architecture

The workflow consists of these LangGraph nodes:

- **PageMonitorNode**: Uses changedetection.io API to create watches and detect changes
- **ChangeAnalysisNode**: Compares HTML snapshots from changedetection.io and identifies differences
- **ScraperContextFetcherNode**: Loads current scraper config and data contract
- **ScraperRefactorAgentNode**: Uses LLM to refactor scrapers based on changes
- **ValidationNode**: Tests updated scrapers against HTML snapshots and validates extracted data
- **ReportNode**: Generates final summary

**ChangeDetectionClient**: A helper class that wraps changedetection.io REST API calls for:
- Creating watches (`POST /api/v1/watch`)
- Getting watch status (`GET /api/v1/watch/{uuid}`)
- Retrieving change history (`GET /api/v1/watch/{uuid}/history`)
- Fetching HTML snapshots (`GET /api/v1/watch/{uuid}/snapshot/{timestamp}?html=true`)

## Setup

### 1. Install Dependencies

```bash
cd langgraph
pip install -r requirements.txt
```

### 2. Set Up API Keys (Optional)

Create a `.env` file in the **project root** (same directory as `docker-compose.yml`):

```bash
# From project root
cp .env.example .env
# Then edit .env and add your API keys
```

Or create `.env` manually:

```bash
# In project root (same directory as docker-compose.yml)
OPENAI_API_KEY=your-openai-api-key-here
CHANGEDETECTION_API_KEY=your-changedetection-api-key-here
```

**Important**: The `.env` file must be in the **project root**, not in the `langgraph/` directory, because Docker Compose reads it from there.

For full LLM-based refactoring, set your OpenAI API key:

```bash
export OPENAI_API_KEY="your-api-key-here"
```

For changedetection.io API authentication (if required):

```bash
export CHANGEDETECTION_API_KEY="your-api-key-here"
```

**Note**: 
- If OpenAI API key is not set, the workflow will use mock refactoring (no LLM calls, but still demonstrates the flow)
- Get your changedetection.io API key from the dashboard: Settings > API
- The API key is optional if changedetection.io is running without authentication

### 3. Start All Services with Docker Compose

The langgraph service is included in docker-compose.yml. Start everything:

```bash
# From project root
docker-compose up -d
```

This will start:
- `changedetection` service at http://localhost:5000 (API at http://changedetection:5000 internally)
- `react-app` at http://localhost:5173 (http://react-app:5173 internally)
- `browser-sockpuppet-chrome` (for changedetection.io)
- `langgraph` service (runs the workflow automatically)

### 4. View Logs

```bash
# View langgraph workflow logs
docker-compose logs -f langgraph

# View all services
docker-compose logs -f
```

## Usage

### 🌐 Web UI (Recommended for Demos)

The LangGraph workflow includes a **Streamlit web interface** for visual demonstration:

```bash
# Start all services
docker-compose up -d

# Access the UI at:
# http://localhost:8501
```

**Features:**
- 📊 Real-time workflow status dashboard
- 🔍 Visual change detection with before/after HTML
- ⚙️ Interactive scraper configuration viewer
- 📜 Change history timeline
- 🎛️ Start/stop monitoring controls

See [README_UI.md](README_UI.md) for detailed UI documentation.

### Using Docker Compose (CLI Mode)

The langgraph service runs automatically when you start docker-compose:

```bash
docker-compose up -d langgraph
```

The workflow will:
- Connect to changedetection.io API at `http://changedetection:5000`
- Create a watch for `http://react-app:5173`
- Monitor for changes every 10 seconds
- Detect when the price changes (every 5 minutes)
- Show the complete workflow when changes are detected

**Note**: The default Docker command runs the Streamlit UI. To use CLI mode instead, override the command:
```bash
docker-compose run --rm langgraph python demo.py
```

### Running Locally

**Web UI:**
```bash
cd langgraph
pip install -r requirements.txt
streamlit run app.py
# Access at http://localhost:8501
```

**CLI Mode:**
```bash
cd langgraph
python demo.py
```

**Note**: When running locally, you may need to adjust URLs:
- Use `http://localhost:5173` for the React app
- Use `http://localhost:5000` for changedetection.io API
- Or set environment variables: `MONITOR_URL` and `CHANGEDETECTION_API_URL`

### Options

```bash
# Monitor a different URL
python demo.py --url http://react-app:5173

# Use different changedetection.io API URL
python demo.py --api-url http://changedetection:5000

# Change check interval (default: 10 seconds)
python demo.py --interval 5

# Run for a specific number of cycles
python demo.py --runs 5

# Run once and exit (useful for testing)
python demo.py --once
```

### Direct Workflow Usage

You can also use the workflow directly:

```python
from workflow import create_workflow

app = create_workflow("http://localhost:5173")

initial_state = {
    "url": "http://localhost:5173",
    "change_detected": False,
    "workflow_status": "monitoring",
    # ... other fields
}

result = app.invoke(initial_state)
```

## What Gets Demonstrated

### For Your Manager Demo

1. **Automatic Change Detection**
   - The workflow continuously monitors the page
   - When the price changes (every 5 minutes), it's automatically detected
   - Shows before/after snapshots

2. **Intelligent Analysis**
   - Analyzes what changed in the DOM
   - Identifies structural vs. content changes
   - Creates a diff summary

3. **LLM-Powered Refactoring**
   - Uses GPT to analyze if selectors need updating
   - Suggests new selectors if DOM structure changed
   - Provides migration notes explaining changes

4. **Validation**
   - Tests the updated scraper against the current page
   - Validates that all required fields are extracted
   - Shows extracted data (name, price, last_update)

5. **Complete Workflow**
   - Shows the full agentic pipeline
   - Demonstrates how it would work in production
   - Generates actionable reports

## Demo Flow Example

```
[Run #1] Checking for changes...
[Monitor] Initial snapshot captured
ℹ️  No changes detected. Monitoring continues...

[Run #2] Checking for changes...
[Monitor] ⚠️  CHANGE DETECTED!
[Monitor] Price changed: $5 → $10

[Change Analysis] Analyzing DOM differences...
[Change Analysis] Diff summary: Price value changed: '$5' → '$10'

[Context Fetcher] Loading scraper configuration...
[Refactor Agent] Analyzing changes and updating scraper...
[Refactor Agent] Updated selectors: {'name': 'h2', 'price': 'span.price-value', ...}

[Validation] Testing updated scraper...
[Validation] Extracted data: {'name': 'Dummy Item', 'price': '$10', 'last_update': '...'}
[Validation] Validation status: passed

============================================================
WORKFLOW REPORT
============================================================
✅ Change detected at 2024-01-15T10:05:00
Change Summary: Price value changed: '$5' → '$10'
Migration Notes: Selectors remain valid. No changes needed...
Validation: PASSED
Extracted data: {...}
============================================================
```

## What's Implemented vs. PRD

### ✅ Implemented (Demo-Ready)

- ✅ Page monitoring using **changedetection.io API**
- ✅ Change detection via changedetection.io watches
- ✅ HTML snapshot retrieval from changedetection.io
- ✅ Change analysis and diff summary
- ✅ LLM-based scraper refactoring agent
- ✅ Validation against data contract
- ✅ Report generation
- ✅ Complete LangGraph workflow
- ✅ Docker Compose integration

### ⏭️ Skipped (Not Needed for Demo)

- ❌ Git integration (CI/CD)
- ❌ RPA platform integration
- ❌ Human-in-loop approval system
- ❌ Rollback mechanisms
- ❌ Production error handling
- ❌ Multiple test URLs
- ❌ Semantic sanity checks (can be added)

## Configuration

### Data Contract

The workflow uses this default data contract (can be customized):

```json
{
  "entity": "Product",
  "fields": [
    {"name": "name", "required": true, "type": "string"},
    {"name": "price", "required": true, "type": "string"},
    {"name": "last_update", "required": false, "type": "string"}
  ]
}
```

### Current Scraper Config

Default selectors (simulated - in production, load from file/repo):

```json
{
  "selectors": {
    "name": "h2",
    "price": "span.price-value",
    "last_update": "p.last-update"
  },
  "method": "css_selector",
  "framework": "playwright"
}
```

## Troubleshooting

### Connection Errors

Make sure all services are running:

```bash
# Check Docker services
docker-compose ps

# Check changedetection.io API
curl http://localhost:5000/api/v1/watch

# Check React app
curl http://localhost:5173
```

### API Authentication

If you get 401/403 errors from changedetection.io:

1. Get your API key from changedetection.io dashboard: Settings > API
2. Set it as environment variable:
   ```bash
   export CHANGEDETECTION_API_KEY="your-key"
   ```
3. Or add to docker-compose.yml environment section

### Network Issues in Docker

If services can't communicate:

- Make sure all services are on the same Docker network (default docker-compose network)
- Use internal hostnames: `changedetection`, `react-app`, `langgraph`
- Check logs: `docker-compose logs langgraph`

### API Key Issues

If you see mock refactoring messages, the workflow still works but won't use LLM. Set `OPENAI_API_KEY` to enable full functionality.

## Next Steps for Production

To make this production-ready:

1. **Persist State**: Store snapshots and configs in a database
2. **Git Integration**: Auto-commit updated scrapers to repo
3. **CI/CD**: Add automated testing pipeline
4. **Notifications**: Send alerts on changes/failures
5. **Human Review**: Add approval workflow for critical changes
6. **Multiple Sites**: Support monitoring multiple URLs
7. **Error Handling**: Robust retry and error recovery

## Files

- `workflow.py`: Main LangGraph workflow implementation with changedetection.io API integration
- `app.py`: **Streamlit web UI** for visual demonstration (recommended for demos)
- `demo.py`: CLI demo script (alternative to UI)
- `requirements.txt`: Python dependencies (includes Streamlit)
- `Dockerfile`: Docker image for langgraph service
- `.streamlit/config.toml`: Streamlit configuration
- `README.md`: This file
- `README_UI.md`: Detailed UI documentation
