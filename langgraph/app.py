#!/usr/bin/env python3
"""
Streamlit UI for LangGraph Scraper Refactoring Workflow Demo.

This provides a visual interface to:
1. Monitor web pages for changes
2. Visualize the workflow state
3. Show change detection and refactoring process
4. Display validation results
"""

import os
import json
import time
import threading
from datetime import datetime
from typing import Dict, Any

import streamlit as st
from workflow import create_workflow, WorkflowState

# Page config
st.set_page_config(
    page_title="LangGraph Scraper Refactoring Demo",
    page_icon="🔄",
    layout="wide"
)

# Initialize session state
if 'workflow_state' not in st.session_state:
    st.session_state.workflow_state = {
        "url": os.getenv("MONITOR_URL", "http://react-app:5173"),
        "watch_uuid": None,
        "timestamp_before": None,
        "timestamp_after": None,
        "html_before": None,
        "html_after": None,
        "dom_diff_summary": None,
        "current_scraper_config": None,
        "data_contract": {},
        "updated_scraper_config": None,
        "migration_notes": None,
        "validation_results": None,
        "change_detected": False,
        "workflow_status": "monitoring",
        "error_message": None
    }

if 'workflow_app' not in st.session_state:
    api_url = os.getenv("CHANGEDETECTION_API_URL", "http://changedetection:5000")
    monitor_url = os.getenv("MONITOR_URL", "http://react-app:5173")
    st.session_state.workflow_app = create_workflow(monitor_url, api_url)

if 'monitoring_active' not in st.session_state:
    st.session_state.monitoring_active = False

if 'run_count' not in st.session_state:
    st.session_state.run_count = 0

if 'history' not in st.session_state:
    st.session_state.history = []

if 'error_message' not in st.session_state:
    st.session_state.error_message = None

if 'current_node' not in st.session_state:
    st.session_state.current_node = None


def run_workflow_step():
    """Run a single workflow step."""
    try:
        st.session_state.error_message = None
        
        # Show progress
        progress_placeholder = st.empty()
        
        result = st.session_state.workflow_app.invoke(st.session_state.workflow_state)
        st.session_state.workflow_state = result
        st.session_state.run_count += 1
        
        # Add to history if change detected
        if result.get("change_detected"):
            st.session_state.history.insert(0, {
                "timestamp": datetime.now().isoformat(),
                "state": result.copy()
            })
            # Keep only last 10 changes
            st.session_state.history = st.session_state.history[:10]
            # Show success message
            st.success("🎉 Change detected! Check the tabs above for details.")
        
        # Determine current node based on status
        status = result.get("workflow_status", "monitoring")
        node_map = {
            "monitoring": "monitor",
            "change_detected": "monitor",
            "refactoring": "refactor",
            "validating": "validate",
            "completed": "report",
            "failed": None  # Failed state doesn't have a current node
        }
        st.session_state.current_node = node_map.get(status)
        
        # Clear progress
        progress_placeholder.empty()
        
        return result
    except Exception as e:
        error_msg = str(e)
        st.session_state.error_message = error_msg
        st.session_state.workflow_state["workflow_status"] = "failed"
        st.session_state.current_node = None
        st.error(f"Error: {error_msg}")
        return None


def get_status_color(status: str) -> str:
    """Get color for workflow status."""
    colors = {
        "monitoring": "🟢",
        "change_detected": "🟡",
        "refactoring": "🔵",
        "validating": "🟣",
        "completed": "✅",
        "failed": "❌"
    }
    return colors.get(status, "⚪")


def display_workflow_graph():
    """Display LangGraph workflow visualization using Streamlit native components."""
    state = st.session_state.workflow_state
    current_node = st.session_state.current_node
    
    # Define workflow nodes and edges
    nodes = {
        "monitor": {"label": "📡 Monitor", "description": "Check for changes", "order": 1},
        "fetch_context": {"label": "📋 Fetch Context", "description": "Load scraper config", "order": 2},
        "analyze": {"label": "🔍 Analyze", "description": "Analyze DOM changes", "order": 3},
        "refactor": {"label": "🤖 Refactor", "description": "LLM updates scrapers", "order": 4},
        "validate": {"label": "✅ Validate", "description": "Test updated scrapers", "order": 5},
        "report": {"label": "📊 Report", "description": "Generate summary", "order": 6},
    }
    
    # Define edges with conditions
    edges = [
        ("monitor", "fetch_context", "if change_detected"),
        ("monitor", "END", "if no change"),
        ("fetch_context", "analyze", ""),
        ("analyze", "refactor", ""),
        ("refactor", "validate", ""),
        ("validate", "report", ""),
        ("report", "END", "")
    ]
    
    st.subheader("🔄 Workflow Graph")
    
    # Show current node
    if current_node:
        node_label = nodes.get(current_node, {}).get('label', current_node)
        st.info(f"**Currently executing:** {node_label}")
    
    # Determine node statuses
    status = state.get("workflow_status", "monitoring")
    node_statuses = {}
    
    for node_id in nodes.keys():
        is_current = (current_node == node_id)
        is_completed = False
        is_failed = False
        
        # Determine status based on workflow state
        if node_id == "monitor":
            is_completed = status in ["monitoring", "change_detected", "refactoring", "validating", "completed"]
            is_failed = status == "failed" and current_node == "monitor"
        elif node_id == "fetch_context":
            is_completed = status in ["refactoring", "validating", "completed"]
            is_failed = status == "failed" and current_node == "fetch_context"
        elif node_id == "analyze":
            is_completed = status in ["refactoring", "validating", "completed"]
            is_failed = status == "failed" and current_node == "analyze"
        elif node_id == "refactor":
            is_completed = status in ["validating", "completed"]
            is_failed = status == "failed" and current_node == "refactor"
        elif node_id == "validate":
            is_completed = status == "completed"
            is_failed = status == "failed" and current_node == "validate"
        elif node_id == "report":
            is_completed = status == "completed"
            is_failed = False
        
        node_statuses[node_id] = {
            "current": is_current,
            "completed": is_completed,
            "failed": is_failed
        }
    
    # Create visual graph representation
    st.markdown("#### 📊 Graph Structure: Nodes and Edges")
    st.caption("This shows the LangGraph workflow structure with all nodes (processing steps) and edges (connections/flow)")
    
    # Display nodes in order with their connections
    for node_id, node_info in sorted(nodes.items(), key=lambda x: x[1]["order"]):
        node_status = node_statuses[node_id]
        
        # Determine visual style
        if node_status["current"]:
            status_icon = "▶️"
            status_text = "Running"
            status_badge = "info"
            border_style = "border-left: 4px solid #3b82f6;"
        elif node_status["failed"]:
            status_icon = "❌"
            status_text = "Failed"
            status_badge = "error"
            border_style = "border-left: 4px solid #ef4444;"
        elif node_status["completed"]:
            status_icon = "✅"
            status_text = "Completed"
            status_badge = "success"
            border_style = "border-left: 4px solid #10b981;"
        else:
            status_icon = "⚪"
            status_text = "Pending"
            status_badge = "secondary"
            border_style = "border-left: 4px solid #6b7280;"
        
        # Create node card with border
        st.markdown(f"""
        <div style='padding: 15px; margin: 10px 0; background: white; {border_style} border-radius: 5px;'>
            <div style='display: flex; align-items: center; justify-content: space-between;'>
                <div style='flex: 1;'>
                    <h3 style='margin: 0;'>{node_info['label']}</h3>
                    <p style='margin: 5px 0 0 0; color: #6b7280; font-size: 0.9em;'>{node_info['description']}</p>
                </div>
                <div style='padding-left: 20px;'>
                    <strong>{status_icon} {status_text}</strong>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Show outgoing edges (connections to other nodes)
        node_edges = [e for e in edges if e[0] == node_id]
        if node_edges:
            edge_cols = st.columns(len(node_edges))
            for idx, (from_node, to_node, condition) in enumerate(node_edges):
                with edge_cols[idx]:
                    if to_node == "END":
                        st.markdown(f"""
                        <div style='text-align: center; padding: 8px; margin: 5px 0; background: #f3f4f6; border-radius: 5px; border: 1px dashed #9ca3af;'>
                            <strong>→ 🏁 End</strong><br>
                            <small style='color: #6b7280;'>{condition if condition else 'Complete'}</small>
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        to_label = nodes.get(to_node, {}).get('label', to_node)
                        st.markdown(f"""
                        <div style='text-align: center; padding: 8px; margin: 5px 0; background: #f3f4f6; border-radius: 5px; border: 1px solid #9ca3af;'>
                            <strong>→ {to_label}</strong><br>
                            <small style='color: #6b7280;'>{condition if condition else 'Next step'}</small>
                        </div>
                        """, unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
    
    # Show error if failed
    if state.get("workflow_status") == "failed":
        error_msg = state.get("error_message") or st.session_state.error_message
        if error_msg:
            st.error(f"**Error:** {error_msg}")
        else:
            st.error("**Workflow failed.** Check logs for details.")
        
        # Show troubleshooting tips
        with st.expander("🔧 Troubleshooting"):
            st.markdown("""
            **Common causes:**
            1. **changedetection.io not accessible** - Check if service is running: `docker-compose ps changedetection`
            2. **API authentication required** - Set `CHANGEDETECTION_API_KEY` in `.env` file
            3. **Network issues** - Verify services are on same Docker network
            4. **Watch creation failed** - Check changedetection.io logs: `docker-compose logs changedetection`
            
            **Quick fixes:**
            - Restart services: `docker-compose restart`
            - Check API connectivity: `curl http://localhost:5000/api/v1/watch`
            - Verify React app: `curl http://localhost:5173`
            """)


def display_workflow_status():
    """Display current workflow status."""
    state = st.session_state.workflow_state
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Status", get_status_color(state.get("workflow_status", "unknown")))
    
    with col2:
        st.metric("Runs", st.session_state.run_count)
    
    with col3:
        change_count = len([h for h in st.session_state.history if h.get("state", {}).get("change_detected")])
        st.metric("Changes Detected", change_count)
    
    # Workflow status badge
    status = state.get("workflow_status", "monitoring")
    status_display = {
        "monitoring": "🟢 Monitoring",
        "change_detected": "🟡 Change Detected",
        "refactoring": "🔵 Refactoring",
        "validating": "🟣 Validating",
        "completed": "✅ Completed",
        "failed": "❌ Failed"
    }
    
    if status == "failed":
        st.error(f"**Current Status:** {status_display.get(status, status)}")
    else:
        st.info(f"**Current Status:** {status_display.get(status, status)}")


def display_watch_info():
    """Display watch information."""
    state = st.session_state.workflow_state
    
    with st.expander("📡 Watch Information", expanded=True):
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**URL:**", state.get("url", "N/A"))
            st.write("**Watch UUID:**", state.get("watch_uuid", "Not created yet"))
            if state.get("watch_uuid"):
                st.info("✅ Watch configured with:\n- Playwright mode (JavaScript support)\n- Price selector: `span.price-value`\n- Check interval: 20 seconds\n- Auto-recheck on each workflow step")
        
        with col2:
            if state.get("timestamp_after"):
                st.write("**Last Check:**", state.get("timestamp_after"))
            if state.get("timestamp_before"):
                st.write("**Previous Check:**", state.get("timestamp_before"))
            
            if state.get("watch_uuid"):
                st.caption("💡 The watch uses Playwright to render JavaScript, so it may take 5-10 seconds per check.")


def display_change_info():
    """Display change detection information."""
    state = st.session_state.workflow_state
    
    if not state.get("change_detected"):
        st.info("ℹ️ No changes detected. Monitoring continues...")
        return
    
    st.success("⚠️ **CHANGE DETECTED!**")
    
    # Change summary
    if state.get("dom_diff_summary"):
        st.subheader("📊 Change Summary")
        st.code(state.get("dom_diff_summary"), language=None)
    
    # HTML comparison
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📄 HTML Before")
        html_before = state.get("html_before", "")
        if html_before:
            st.code(html_before[:500] + "..." if len(html_before) > 500 else html_before, language="html")
        else:
            st.info("No previous snapshot")
    
    with col2:
        st.subheader("📄 HTML After")
        html_after = state.get("html_after", "")
        if html_after:
            st.code(html_after[:500] + "..." if len(html_after) > 500 else html_after, language="html")
        else:
            st.info("No current snapshot")


def display_scraper_config():
    """Display scraper configuration."""
    state = st.session_state.workflow_state
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🔧 Current Scraper Config")
        current_config = state.get("current_scraper_config")
        if current_config:
            st.json(current_config)
        else:
            st.info("No configuration loaded")
    
    with col2:
        st.subheader("🔄 Updated Scraper Config")
        updated_config = state.get("updated_scraper_config")
        if updated_config:
            st.json(updated_config)
        else:
            st.info("No updates yet")
    
    # Migration notes
    if state.get("migration_notes"):
        st.subheader("📝 Migration Notes")
        st.markdown(state.get("migration_notes"))


def display_validation_results():
    """Display validation results."""
    state = st.session_state.workflow_state
    results = state.get("validation_results")
    
    if not results:
        return
    
    st.subheader("✅ Validation Results")
    
    status = results.get("status", "unknown")
    if status == "passed":
        st.success("✅ **Validation PASSED**")
        
        extracted_data = results.get("extracted_data", {})
        if extracted_data:
            st.subheader("📦 Extracted Data")
            
            # Display as metrics
            cols = st.columns(len(extracted_data))
            for idx, (key, value) in enumerate(extracted_data.items()):
                with cols[idx]:
                    st.metric(key.replace("_", " ").title(), value or "N/A")
            
            # Also show as JSON
            with st.expander("View Raw Data"):
                st.json(extracted_data)
    else:
        st.error(f"❌ **Validation FAILED**")
        st.write("**Reason:**", results.get("reason", "Unknown error"))
        
        if results.get("missing_fields"):
            st.warning(f"Missing fields: {', '.join(results['missing_fields'])}")
        if results.get("empty_fields"):
            st.warning(f"Empty fields: {', '.join(results['empty_fields'])}")


def display_history():
    """Display change history."""
    if not st.session_state.history:
        return
    
    st.subheader("📜 Change History")
    
    for idx, entry in enumerate(st.session_state.history):
        with st.expander(f"Change #{idx + 1} - {entry['timestamp']}"):
            state = entry.get("state", {})
            
            if state.get("dom_diff_summary"):
                st.write("**Summary:**", state.get("dom_diff_summary"))
            
            if state.get("validation_results"):
                results = state.get("validation_results")
                status = results.get("status", "unknown")
                st.write("**Validation:**", "✅ PASSED" if status == "passed" else "❌ FAILED")
                
                if status == "passed" and results.get("extracted_data"):
                    st.json(results.get("extracted_data"))


def main():
    """Main Streamlit app."""
    st.title("🔄 LangGraph Scraper Refactoring Demo")
    st.markdown("**Automatic scraper refactoring when web pages change**")
    
    # Sidebar controls
    with st.sidebar:
        st.header("⚙️ Controls")
        
        # URL configuration
        monitor_url = st.text_input(
            "Monitor URL",
            value=st.session_state.workflow_state.get("url", "http://react-app:5173"),
            help="URL to monitor. Use 'localhost:PORT' for host machine apps, or 'react-app:5173' for Docker services. Auto-converts to correct format."
        )
        
        st.caption("💡 **Tip:** For host machine apps (localhost:3000, etc.), use `http://localhost:PORT`. The workflow will convert it automatically.")
        
        api_url = st.text_input(
            "changedetection.io API URL",
            value=os.getenv("CHANGEDETECTION_API_URL", "http://changedetection:5000"),
            help="changedetection.io API endpoint"
        )
        
        check_interval = st.slider(
            "Check Interval (seconds)",
            min_value=5,
            max_value=60,
            value=10,
            step=5
        )
        
        # Control buttons
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("▶️ Start Monitoring", disabled=st.session_state.monitoring_active, type="primary"):
                st.session_state.monitoring_active = True
                st.session_state.workflow_state["url"] = monitor_url
                # Recreate workflow with new URLs
                st.session_state.workflow_app = create_workflow(monitor_url, api_url)
                st.success("Monitoring started!")
                st.rerun()
        
        with col2:
            if st.button("⏹️ Stop Monitoring", disabled=not st.session_state.monitoring_active):
                st.session_state.monitoring_active = False
                st.info("Monitoring stopped.")
                st.rerun()
        
        if st.button("🔄 Run Once", use_container_width=True):
            if not st.session_state.monitoring_active:
                st.session_state.workflow_state["url"] = monitor_url
                st.session_state.workflow_app = create_workflow(monitor_url, api_url)
            with st.spinner("Running workflow step (this may take 10-15 seconds for Playwright to render)..."):
                result = run_workflow_step()
                if result:
                    if result.get("change_detected"):
                        st.success("🎉 Change detected! Check the tabs above for details.")
                    else:
                        st.info("✅ Workflow step completed. No changes detected yet.")
            time.sleep(0.5)  # Brief pause to show message
            st.rerun()
        
        st.divider()
        st.caption("💡 Tip: Use 'Run Once' to manually trigger checks. For continuous monitoring, keep clicking it or use the CLI version.")
        
        if st.button("🗑️ Clear History"):
            st.session_state.history = []
            st.session_state.run_count = 0
            st.rerun()
        
        # API key status
        st.divider()
        st.subheader("🔑 API Keys")
        
        openai_key = os.getenv("OPENAI_API_KEY")
        if openai_key:
            st.success("✅ OpenAI API Key set")
        else:
            st.warning("⚠️ OpenAI API Key not set (using mock refactoring)")
        
        changedetection_key = os.getenv("CHANGEDETECTION_API_KEY")
        if changedetection_key:
            st.success("✅ changedetection.io API Key set")
        else:
            st.info("ℹ️ changedetection.io API Key not set (may require auth)")
        
        # Troubleshooting info
        st.divider()
        with st.expander("❓ Troubleshooting: Monitoring localhost URLs"):
            st.markdown("""
            **Monitoring Host Machine's localhost:**
            
            - **For localhost:5173** (React app in Docker): Use `http://react-app:5173` or just `localhost:5173` (auto-converts)
            - **For localhost:3000** (app on host): Use `http://localhost:3000` (auto-converts to `host.docker.internal:3000`)
            - **In changedetection.io web UI**: Use `http://host.docker.internal:PORT` for host machine apps
            
            **Why `localhost` doesn't work directly:**
            - Inside Docker, `localhost` = the container itself, not your host machine
            - Solution: Use `host.docker.internal` to access host machine (configured in docker-compose.yml)
            
            **If still having issues:**
            - Restart services: `docker-compose restart`
            - Check network: `docker-compose exec changedetection curl http://host.docker.internal:5173`
            - Verify services: `docker-compose ps`
            """)
    
    # Main content area
    display_workflow_status()
    
    # Tabs for different views
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Overview",
        "🔄 Workflow Graph",
        "🔍 Change Detection",
        "⚙️ Scraper Config",
        "📜 History"
    ])
    
    with tab1:
        st.header("Overview")
        display_watch_info()
        
        if st.session_state.workflow_state.get("change_detected"):
            st.divider()
            display_change_info()
            st.divider()
            display_validation_results()
    
    with tab2:
        st.header("Workflow Graph")
        display_workflow_graph()
    
    with tab3:
        st.header("Change Detection")
        display_change_info()
    
    with tab4:
        st.header("Scraper Configuration")
        display_scraper_config()
        st.divider()
        display_validation_results()
    
    with tab5:
        st.header("Change History")
        display_history()
    
    # Show monitoring status
    if st.session_state.monitoring_active:
        st.info("🟢 Monitoring is active. Use 'Run Once' button to check for changes.")


if __name__ == "__main__":
    main()

