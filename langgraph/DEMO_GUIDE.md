# Demo Guide for Manager

## Quick Start

1. **Start all services:**
   ```bash
   docker-compose up -d
   ```

2. **Open the Web UI:**
   ```
   http://localhost:8501
   ```
   
   That's it! The UI is ready to demo.

3. **Alternative: CLI Mode** (if you prefer command-line):
   ```bash
   cd langgraph
   pip install -r requirements.txt
   python demo.py
   ```

## What to Show

### 1. The Problem (30 seconds)
- Show the React app: http://localhost:5173
- Explain: "This page shows a price that changes every 5 minutes"
- Point out: "If we had a scraper monitoring this, it would break when the page structure changes"

### 2. The Solution - Web UI (2 minutes)
- Open the LangGraph UI: http://localhost:8501
- **Show the Dashboard:**
  - Point out the status indicators (🟢 Monitoring)
  - Show the metrics (runs, changes detected)
  
- **Start Monitoring:**
  - Click "Start Monitoring" in the sidebar
  - Show real-time status updates
  
- **When Change Detected (or use "Run Once"):**
  - Show the "Change Detected" alert
  - Switch to "Change Detection" tab:
    - Show before/after HTML comparison
    - Point out the price change
  - Switch to "Scraper Config" tab:
    - Show current vs updated selectors
    - Show migration notes
  - Show validation results:
    - Extracted data (name, price, last_update)
    - Validation status (✅ PASSED)

### 3. The Output (1 minute)
- Show the "History" tab:
  - Timeline of all changes
  - Expand a change to show full details
- Point out:
  - ✅ Automatic change detection
  - ✅ LLM analyzes what changed
  - ✅ Scraper automatically refactored
  - ✅ Validation confirms it works
  - ✅ Complete audit trail

### 4. The Architecture (1 minute)
- Explain the LangGraph nodes:
  - Monitor → Detect → Analyze → Refactor → Validate → Report
- Show how it's extensible:
  - Can add Git integration
  - Can add human approval
  - Can monitor multiple sites

## Key Talking Points

### ✅ What Works Now
- **Automatic monitoring**: Continuously watches for changes
- **Intelligent detection**: Knows when structure vs. content changes
- **LLM-powered refactoring**: Updates selectors automatically
- **Validation**: Tests before deploying
- **Complete workflow**: End-to-end automation

### 🚀 Future Enhancements (Mention but don't implement)
- Git integration for auto-commits
- CI/CD pipeline integration
- Human-in-loop for critical changes
- Multi-site monitoring
- Rollback mechanisms

## Demo Script

```
"Let me show you our agentic scraper refactoring system.

[Open browser to localhost:5173]
This is a demo page where the price changes every 5 minutes.

[Open LangGraph UI at localhost:8501]
Here's our visual dashboard for the workflow.

[Click "Start Monitoring"]
The system is now monitoring the page using changedetection.io.

[Show dashboard]
You can see:
- Real-time status (currently monitoring)
- Number of checks performed
- Changes detected counter

[When change detected, or click "Run Once"]
When a change is detected, watch what happens:

[Switch to "Change Detection" tab]
1. The system captures before/after HTML snapshots
2. Shows you exactly what changed (price: $5 → $10)

[Switch to "Scraper Config" tab]
3. Uses GPT to analyze if scrapers need updating
4. Shows the updated selectors
5. Provides migration notes explaining changes

[Show validation results]
6. Tests the updated scraper
7. Shows extracted data (name, price, last_update)
8. Validates everything works (✅ PASSED)

[Show History tab]
And we have a complete audit trail of all changes.

This demonstrates how we can automatically maintain scrapers
without manual intervention when websites change - all visualized
in real-time through this dashboard."
```

## Troubleshooting

If something doesn't work:

1. **UI not loading:**
   - Check: `docker-compose ps langgraph`
   - Check logs: `docker-compose logs langgraph`
   - Verify port 8501: `curl http://localhost:8501`

2. **React app not accessible:**
   - Check: `docker-compose ps`
   - Restart: `docker-compose restart react-app`
   - Verify: `curl http://localhost:5173`

3. **No changes detected:**
   - Price changes every 5 minutes (at :00, :05, :10, etc.)
   - Wait for the next 5-minute mark
   - Or click "Run Once" button in the UI to test immediately

4. **API key not set:**
   - That's fine! It will use mock refactoring
   - Still demonstrates the complete workflow
   - Set `OPENAI_API_KEY` for real LLM refactoring
   - UI shows API key status in the sidebar

## Expected Output (Web UI)

When a change is detected in the UI, you'll see:

### Dashboard Updates:
- Status changes from 🟢 Monitoring to 🟡 Change Detected
- "Changes Detected" counter increments
- Success alert appears

### Change Detection Tab:
- **Change Summary**: "Price value changed: '$5' → '$10'"
- **HTML Before**: Previous HTML snapshot
- **HTML After**: Current HTML snapshot

### Scraper Config Tab:
- **Current Config**: Original selectors (JSON)
- **Updated Config**: New selectors (JSON)
- **Migration Notes**: Explanation of changes

### Validation Results:
- ✅ **Validation PASSED** badge
- **Extracted Data** metrics:
  - Name: "Dummy Item"
  - Price: "$10"
  - Last Update: timestamp
- Raw JSON data in expandable section

### History Tab:
- New entry added with timestamp
- Expandable to show full details
- All past changes visible in timeline

## Time Breakdown

- **Setup**: 2 minutes
- **Demo**: 5 minutes
- **Q&A**: 3 minutes
- **Total**: ~10 minutes

Perfect for a quick demo!

