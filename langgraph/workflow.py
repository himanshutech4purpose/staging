"""
LangGraph workflow for automatic scraper refactoring when web pages change.

This implements the agentic workflow described in the PRD:
1. Monitor & detect structural changes (using changedetection.io)
2. Fetch context for the agent
3. LLM Refactor Agent
4. Validation Agent
5. Deployment / RPA update (demo only)
"""

import os
import json
import time
import re
import requests
from typing import TypedDict, Literal
from datetime import datetime

from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from bs4 import BeautifulSoup
from dotenv import load_dotenv

load_dotenv()


class WorkflowState(TypedDict):
    """State passed between workflow nodes."""
    url: str
    watch_uuid: str | None
    timestamp_before: str | None
    timestamp_after: str | None
    html_before: str | None
    html_after: str | None
    dom_diff_summary: str | None
    current_scraper_config: dict | None
    data_contract: dict
    updated_scraper_config: dict | None
    migration_notes: str | None
    validation_results: dict | None
    change_detected: bool
    workflow_status: Literal["monitoring", "change_detected", "refactoring", "validating", "completed", "failed"]
    error_message: str | None


class ChangeDetectionClient:
    """Client for changedetection.io API."""
    
    def __init__(self, base_url: str = "http://changedetection:5000", api_key: str | None = None):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key or os.getenv("CHANGEDETECTION_API_KEY", "")
        self.headers = {
            "Content-Type": "application/json",
        }
        if self.api_key:
            self.headers["x-api-key"] = self.api_key
    
    def create_watch(self, url: str, title: str | None = None) -> dict:
        """Create a new watch in changedetection.io with proper settings for JavaScript content."""
        # Convert localhost URLs to accessible hostnames
        # If URL contains localhost, convert to host.docker.internal (for host machine access)
        # or react-app (if it's the React app in Docker)
        if "localhost" in url or "127.0.0.1" in url:
            # Extract port if present
            port_match = re.search(r':(\d+)', url)
            port = port_match.group(1) if port_match else "5173"
            
            # Check if it's port 5173 (React app) - use Docker network hostname
            if port == "5173":
                url = f"http://react-app:{port}"
                print(f"[Client] Converted localhost:5173 to Docker network URL: {url}")
            else:
                # For other ports (like 3000), use host.docker.internal to access host machine
                url = f"http://host.docker.internal:{port}"
                print(f"[Client] Converted localhost:{port} to host.docker.internal:{port} (accessing host machine)")
        
        payload = {
            "url": url,
            # Use Playwright/browser mode to handle JavaScript-rendered content
            "fetch_backend": "html_webdriver",
            # Target the price element specifically
            "include_filters": ["span.price-value"],
            # Check frequently (every 20 seconds to catch minute-based changes)
            "time_between_check": {
                "seconds": 20
            },
            "time_between_check_use_default": False
        }
        if title:
            payload["title"] = title
        
        print(f"[Client] Creating watch with URL: {url}")
        response = requests.post(
            f"{self.base_url}/api/v1/watch",
            json=payload,
            headers=self.headers,
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    
    def update_watch(self, uuid: str, **kwargs) -> dict:
        """Update watch settings."""
        response = requests.put(
            f"{self.base_url}/api/v1/watch/{uuid}",
            json=kwargs,
            headers=self.headers,
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    
    def get_watch(self, uuid: str) -> dict:
        """Get watch information."""
        response = requests.get(
            f"{self.base_url}/api/v1/watch/{uuid}",
            headers=self.headers,
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    
    def get_watch_history(self, uuid: str) -> list:
        """Get list of change timestamps."""
        response = requests.get(
            f"{self.base_url}/api/v1/watch/{uuid}/history",
            headers=self.headers,
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    
    def get_snapshot(self, uuid: str, timestamp: str, html: bool = True) -> str | None:
        """Get HTML or text snapshot. Returns None if snapshot not found."""
        # Correct endpoint: /api/v1/watch/{uuid}/history/{timestamp}
        params = {"html": "true"} if html else {}
        url = f"{self.base_url}/api/v1/watch/{uuid}/history/{timestamp}"
        try:
            response = requests.get(
                url,
                headers=self.headers,
                params=params,
                timeout=10
            )
            if response.status_code == 404:
                print(f"[Client] Snapshot not found: {timestamp} (may not exist yet)")
                return None
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            print(f"[Client] Error fetching snapshot {timestamp}: {e}")
            return None
    
    def trigger_recheck(self, uuid: str) -> bool:
        """Trigger immediate recheck of a watch."""
        response = requests.get(
            f"{self.base_url}/api/v1/watch/{uuid}?recheck=true",
            headers=self.headers,
            timeout=10
        )
        return response.status_code == 200


class PageMonitorNode:
    """Node 1: Monitor page using changedetection.io API."""
    
    def __init__(self, url: str = "http://react-app:5173", api_base_url: str = "http://changedetection:5000"):
        self.url = url
        self.client = ChangeDetectionClient(api_base_url)
        self.watch_uuid = None
        self.last_change_timestamp = None
        self.last_price_value = None  # Store last detected price
    
    def __call__(self, state: WorkflowState) -> WorkflowState:
        """Monitor page using changedetection.io."""
        url = state.get('url', self.url)
        watch_uuid = state.get('watch_uuid')
        
        print(f"\n[Monitor] Checking watch for: {url}")
        
        try:
            # Create watch if it doesn't exist
            if not watch_uuid:
                print("[Monitor] Creating new watch in changedetection.io...")
                result = self.client.create_watch(url, title="LangGraph Price Monitor")
                watch_uuid = result.get('uuid')
                print(f"[Monitor] Watch created with UUID: {watch_uuid}")
                print("[Monitor] Watch configured for JavaScript content (Playwright mode)")
                print("[Monitor] Targeting price element: span.price-value")
                # Trigger immediate check
                print("[Monitor] Triggering initial check...")
                self.client.trigger_recheck(watch_uuid)
                # Wait for initial check to complete (Playwright takes longer)
                time.sleep(10)
            
            # Get initial watch status before recheck
            watch_info_before = self.client.get_watch(watch_uuid)
            initial_last_checked = watch_info_before.get('last_checked', 0)
            
            # Always trigger a recheck to get fresh data
            print("[Monitor] Triggering recheck to get latest content...")
            recheck_success = self.client.trigger_recheck(watch_uuid)
            if not recheck_success:
                print("[Monitor] Warning: Recheck trigger may have failed")
            
            # Wait for Playwright to complete and poll for completion
            print("[Monitor] Waiting for Playwright to render page...")
            
            # Poll for check completion (up to 20 seconds)
            max_wait = 20
            check_interval = 2
            waited = 0
            while waited < max_wait:
                time.sleep(check_interval)
                waited += check_interval
                watch_info = self.client.get_watch(watch_uuid)
                current_last_checked = watch_info.get('last_checked', 0)
                if current_last_checked > initial_last_checked:
                    print(f"[Monitor] Check completed after {waited} seconds")
                    break
                print(f"[Monitor] Still waiting... ({waited}s/{max_wait}s)")
            else:
                print(f"[Monitor] Warning: Check may not have completed after {max_wait} seconds")
            
            # Get final watch status after recheck
            watch_info = self.client.get_watch(watch_uuid)
            last_changed = watch_info.get('last_changed')
            last_checked = watch_info.get('last_checked', 0)
            history_n = watch_info.get('history_n', 0)
            
            print(f"[Monitor] Watch status - Last checked: {last_checked}, History entries: {history_n}, Last changed: {last_changed}")
            
            # Get the latest snapshot to check current price
            history = self.client.get_watch_history(watch_uuid)
            change_detected = False
            html_before = None
            html_after = None
            timestamp_before = None
            timestamp_after = None
            
            if len(history) > 0:
                # Get latest snapshot
                timestamps = sorted(history.keys(), key=int)
                timestamp_after = timestamps[-1]
                html_after = self.client.get_snapshot(watch_uuid, timestamp_after, html=True)
                
                # Extract current price from HTML
                if html_after:
                    try:
                        soup = BeautifulSoup(html_after, 'lxml')
                        price_elem = soup.find('span', class_='price-value')
                        current_price = price_elem.get_text(strip=True) if price_elem else None
                        
                        print(f"[Monitor] Current price from snapshot: {current_price}")
                        print(f"[Monitor] Last known price: {self.last_price_value}")
                        
                        # Compare prices to detect change
                        if current_price and current_price != self.last_price_value:
                            change_detected = True
                            print(f"[Monitor] ⚠️  PRICE CHANGE DETECTED! {self.last_price_value} → {current_price}")
                            self.last_price_value = current_price
                            
                            # Also check if changedetection.io detected it
                            if last_changed and last_changed != self.last_change_timestamp:
                                print(f"[Monitor] changedetection.io also detected change at: {last_changed}")
                                self.last_change_timestamp = last_changed
                        elif current_price:
                            # First time seeing a price, store it
                            if self.last_price_value is None:
                                print(f"[Monitor] Initial price recorded: {current_price}")
                                self.last_price_value = current_price
                            else:
                                print(f"[Monitor] No price change detected (still {current_price})")
                    except Exception as e:
                        print(f"[Monitor] Error parsing HTML snapshot: {e}")
                
                # Get before snapshot if change detected
                if change_detected and len(history) >= 2:
                    timestamp_before = timestamps[-2]  # Previous snapshot
                    html_before = self.client.get_snapshot(watch_uuid, timestamp_before, html=True)
                    if not html_before:
                        print(f"[Monitor] Warning: Could not retrieve before snapshot {timestamp_before}")
                elif change_detected:
                    # Only one snapshot, but we detected change via price comparison
                    print("[Monitor] Change detected via price comparison (only one snapshot in history)")
            
            # Also check changedetection.io's change detection (as a fallback)
            if not change_detected and last_changed and last_changed != self.last_change_timestamp:
                change_detected = True
                print(f"[Monitor] ⚠️  CHANGE DETECTED by changedetection.io! (timestamp: {last_changed})")
                self.last_change_timestamp = last_changed
                
                # Get snapshots
                if len(history) >= 2:
                    timestamps = sorted(history.keys(), key=int)
                    timestamp_after = timestamps[-1]
                    timestamp_before = timestamps[-2]
                    html_after = self.client.get_snapshot(watch_uuid, timestamp_after, html=True)
                    html_before = self.client.get_snapshot(watch_uuid, timestamp_before, html=True)
                    if not html_after:
                        print(f"[Monitor] Warning: Could not retrieve after snapshot {timestamp_after}")
                    if not html_before:
                        print(f"[Monitor] Warning: Could not retrieve before snapshot {timestamp_before}")
            
            return {
                **state,
                "watch_uuid": watch_uuid,
                "html_before": html_before,
                "html_after": html_after,
                "timestamp_before": str(timestamp_before) if timestamp_before else None,
                "timestamp_after": str(timestamp_after) if timestamp_after else None,
                "change_detected": change_detected,
                "workflow_status": "change_detected" if change_detected else "monitoring"
            }
            
        except requests.exceptions.RequestException as e:
            error_msg = f"API Error: {str(e)}"
            print(f"[Monitor] {error_msg}")
            return {
                **state,
                "watch_uuid": watch_uuid,
                "workflow_status": "failed",
                "error_message": error_msg
            }
        except Exception as e:
            error_msg = f"Error: {str(e)}"
            print(f"[Monitor] {error_msg}")
            return {
                **state,
                "watch_uuid": watch_uuid,
                "workflow_status": "failed",
                "error_message": error_msg
            }


class ChangeAnalysisNode:
    """Node 2: Analyze changes and create diff summary."""
    
    def __call__(self, state: WorkflowState) -> WorkflowState:
        """Analyze DOM changes and create a summary."""
        if not state.get("change_detected"):
            return state
        
        print("\n[Change Analysis] Analyzing DOM differences...")
        
        html_before = state.get("html_before", "")
        html_after = state.get("html_after", "")
        
        if not html_after:
            error_msg = "No HTML content available for analysis"
            return {
                **state,
                "dom_diff_summary": error_msg,
                "workflow_status": "failed",
                "error_message": error_msg
            }
        
        # Parse HTML to extract key information
        soup_before = BeautifulSoup(html_before, 'lxml') if html_before else None
        soup_after = BeautifulSoup(html_after, 'lxml')
        
        diff_summary = []
        
        # Extract price information
        price_after = None
        price_before = None
        
        if soup_after:
            price_elem_after = soup_after.find('span', class_='price-value')
            if price_elem_after:
                price_after = price_elem_after.get_text(strip=True)
        
        if soup_before:
            price_elem_before = soup_before.find('span', class_='price-value')
            if price_elem_before:
                price_before = price_elem_before.get_text(strip=True)
        
        if price_before and price_after and price_before != price_after:
            diff_summary.append(
                f"Price value changed: '{price_before}' → '{price_after}'"
            )
        elif price_after:
            diff_summary.append(f"Price detected: '{price_after}'")
        
        # Check for structural changes
        if soup_before and soup_after:
            before_structure = self._get_structure(soup_before)
            after_structure = self._get_structure(soup_after)
            
            if before_structure != after_structure:
                diff_summary.append("Structural changes detected in DOM hierarchy")
        
        diff_text = "\n".join(diff_summary) if diff_summary else "Content changes detected"
        
        print(f"[Change Analysis] Diff summary: {diff_text}")
        
        return {
            **state,
            "dom_diff_summary": diff_text,
            "workflow_status": "refactoring"
        }
    
    def _get_structure(self, soup: BeautifulSoup) -> str:
        """Get simplified DOM structure."""
        item_card = soup.find('div', class_='item-card')
        if not item_card:
            return ""
        
        # Get tag hierarchy
        structure = []
        for elem in item_card.find_all(['h2', 'span', 'div', 'p']):
            if elem.get('class'):
                structure.append(f"{elem.name}.{'.'.join(elem.get('class', []))}")
        
        return " > ".join(structure[:10])  # Limit to first 10 elements


class ScraperContextFetcherNode:
    """Node 2b: Fetch current scraper config and data contract."""
    
    def __call__(self, state: WorkflowState) -> WorkflowState:
        """Load current scraper configuration."""
        print("\n[Context Fetcher] Loading scraper configuration...")
        
        # Default data contract for price tracking
        data_contract = {
            "entity": "Product",
            "fields": [
                {"name": "name", "required": True, "type": "string"},
                {"name": "price", "required": True, "type": "string"},
                {"name": "last_update", "required": False, "type": "string"}
            ]
        }
        
        # Current scraper config (simulated - in real scenario, load from file/repo)
        current_config = {
            "selectors": {
                "name": "h2",
                "price": "span.price-value",
                "last_update": "p.last-update"
            },
            "method": "css_selector",
            "framework": "playwright"
        }
        
        print(f"[Context Fetcher] Data contract: {json.dumps(data_contract, indent=2)}")
        print(f"[Context Fetcher] Current selectors: {current_config['selectors']}")
        
        return {
            **state,
            "data_contract": data_contract,
            "current_scraper_config": current_config
        }


class ScraperRefactorAgentNode:
    """Node 3: LLM-based scraper refactoring agent."""
    
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("⚠️  WARNING: OPENAI_API_KEY not set. Using mock refactoring.")
            self.llm = None
        else:
            self.llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    
    def __call__(self, state: WorkflowState) -> WorkflowState:
        """Use LLM to refactor scraper based on changes."""
        if not state.get("change_detected"):
            return state
        
        print("\n[Refactor Agent] Analyzing changes and updating scraper...")
        
        current_config = state.get("current_scraper_config", {})
        dom_diff = state.get("dom_diff_summary", "")
        html_before = state.get("html_before", "")
        html_after = state.get("html_after", "")
        data_contract = state.get("data_contract", {})
        
        if self.llm is None:
            # Mock refactoring for demo
            print("[Refactor Agent] Using mock refactoring (no API key)")
            updated_config = current_config.copy()
            migration_notes = (
                f"Change detected: {dom_diff}\n"
                "Selectors remain valid. No changes needed to scraper configuration."
            )
        else:
            # Use LLM for actual refactoring
            prompt = self._build_refactor_prompt(
                current_config, dom_diff, html_before, html_after, data_contract
            )
            
            try:
                messages = [
                    SystemMessage(content="You are an expert web scraper refactoring agent. "
                                       "Analyze DOM changes and update CSS selectors accordingly. "
                                       "Return only valid JSON with 'updated_config' and 'migration_notes'."),
                    HumanMessage(content=prompt)
                ]
                
                response = self.llm.invoke(messages)
                result = json.loads(response.content)
                
                updated_config = result.get("updated_config", current_config)
                migration_notes = result.get("migration_notes", "No changes needed")
                
            except Exception as e:
                print(f"[Refactor Agent] Error: {e}. Using current config.")
                updated_config = current_config
                migration_notes = f"Error during refactoring: {e}"
        
        print(f"[Refactor Agent] Updated selectors: {updated_config.get('selectors', {})}")
        print(f"[Refactor Agent] Migration notes: {migration_notes[:200]}...")
        
        return {
            **state,
            "updated_scraper_config": updated_config,
            "migration_notes": migration_notes,
            "workflow_status": "validating"
        }
    
    def _build_refactor_prompt(self, current_config, dom_diff, html_before, html_after, data_contract):
        """Build prompt for LLM refactoring."""
        # Extract relevant HTML snippets
        soup_before = BeautifulSoup(html_before, 'lxml') if html_before else None
        soup_after = BeautifulSoup(html_after, 'lxml') if html_after else None
        
        price_elem_before = soup_before.find('span', class_='price-value') if soup_before else None
        price_elem_after = soup_after.find('span', class_='price-value') if soup_after else None
        
        return f"""
Analyze the following DOM changes and update the scraper configuration if needed.

CURRENT SCRAPER CONFIG:
{json.dumps(current_config, indent=2)}

DATA CONTRACT (what we must extract):
{json.dumps(data_contract, indent=2)}

CHANGE SUMMARY:
{dom_diff}

HTML BEFORE (relevant section):
{str(price_elem_before) if price_elem_before else 'N/A'}

HTML AFTER (relevant section):
{str(price_elem_after) if price_elem_after else 'N/A'}

TASK:
1. Determine if current CSS selectors still work with the new DOM
2. If selectors need updating, provide new selectors
3. Explain what changed and why the update was needed

Return JSON in this format:
{{
    "updated_config": {{
        "selectors": {{
            "name": "...",
            "price": "...",
            "last_update": "..."
        }},
        "method": "css_selector",
        "framework": "playwright"
    }},
    "migration_notes": "Explanation of changes..."
}}
"""


class ValidationNode:
    """Node 4: Validate updated scraper against test URLs."""
    
    def __init__(self, url: str = "http://react-app:5173"):
        self.url = url
    
    def __call__(self, state: WorkflowState) -> WorkflowState:
        """Test the updated scraper configuration."""
        if not state.get("change_detected"):
            return state
        
        print("\n[Validation] Testing updated scraper...")
        
        updated_config = state.get("updated_scraper_config")
        data_contract = state.get("data_contract", {})
        html_after = state.get("html_after", "")
        
        if not updated_config:
            error_msg = "No updated scraper configuration available"
            return {
                **state,
                "validation_results": {"status": "failed", "reason": error_msg},
                "workflow_status": "failed",
                "error_message": error_msg
            }
        
        if not html_after:
            error_msg = "No HTML content available for validation"
            return {
                **state,
                "validation_results": {"status": "failed", "reason": error_msg},
                "workflow_status": "failed",
                "error_message": error_msg
            }
        
        try:
            # Parse HTML and extract using selectors
            soup = BeautifulSoup(html_after, 'lxml')
            selectors = updated_config.get("selectors", {})
            extracted_data = {}
            
            # Extract each field
            for field_name, selector in selectors.items():
                try:
                    element = soup.select_one(selector)
                    if element:
                        extracted_data[field_name] = element.get_text(strip=True)
                    else:
                        extracted_data[field_name] = None
                except Exception as e:
                    print(f"[Validation] Error extracting {field_name}: {e}")
                    extracted_data[field_name] = None
            
            # Validate against data contract
            validation_results = self._validate_data(extracted_data, data_contract)
            
            print(f"[Validation] Extracted data: {extracted_data}")
            print(f"[Validation] Validation status: {validation_results['status']}")
            
            error_msg = None
            if validation_results["status"] != "passed":
                error_msg = validation_results.get("reason", "Validation failed")
            
            return {
                **state,
                "validation_results": validation_results,
                "workflow_status": "completed" if validation_results["status"] == "passed" else "failed",
                "error_message": error_msg
            }
            
        except Exception as e:
            error_msg = f"Validation error: {str(e)}"
            print(f"[Validation] {error_msg}")
            return {
                **state,
                "validation_results": {"status": "failed", "reason": error_msg},
                "workflow_status": "failed",
                "error_message": error_msg
            }
    
    def _validate_data(self, extracted_data: dict, data_contract: dict) -> dict:
        """Validate extracted data against contract."""
        required_fields = [
            field["name"] for field in data_contract.get("fields", [])
            if field.get("required", False)
        ]
        
        missing_fields = []
        empty_fields = []
        
        for field_name in required_fields:
            if field_name not in extracted_data:
                missing_fields.append(field_name)
            elif not extracted_data[field_name]:
                empty_fields.append(field_name)
        
        if missing_fields or empty_fields:
            return {
                "status": "failed",
                "missing_fields": missing_fields,
                "empty_fields": empty_fields,
                "extracted_data": extracted_data
            }
        
        return {
            "status": "passed",
            "extracted_data": extracted_data,
            "message": "All required fields extracted successfully"
        }


class ReportNode:
    """Node 5: Generate summary report."""
    
    def __call__(self, state: WorkflowState) -> WorkflowState:
        """Generate final report."""
        print("\n" + "="*60)
        print("WORKFLOW REPORT")
        print("="*60)
        
        if state.get("change_detected"):
            print(f"✅ Change detected at {state.get('timestamp_after')}")
            print(f"\nChange Summary:\n{state.get('dom_diff_summary', 'N/A')}")
            
            if state.get("migration_notes"):
                print(f"\nMigration Notes:\n{state.get('migration_notes')}")
            
            if state.get("validation_results"):
                results = state.get("validation_results")
                print(f"\nValidation: {results.get('status', 'unknown').upper()}")
                if results.get("status") == "passed":
                    print(f"Extracted data: {json.dumps(results.get('extracted_data', {}), indent=2)}")
                else:
                    print(f"Reason: {results.get('reason', 'N/A')}")
        else:
            print("ℹ️  No changes detected. Monitoring continues...")
        
        print("="*60 + "\n")
        
        return state


def create_workflow(
    url: str = "http://react-app:5173",
    api_base_url: str = "http://changedetection:5000"
):
    """Create and configure the LangGraph workflow."""
    
    # Initialize nodes
    monitor = PageMonitorNode(url, api_base_url)
    change_analysis = ChangeAnalysisNode()
    context_fetcher = ScraperContextFetcherNode()
    refactor_agent = ScraperRefactorAgentNode()
    validator = ValidationNode(url)
    reporter = ReportNode()
    
    # Create graph
    workflow = StateGraph(WorkflowState)
    
    # Add nodes
    workflow.add_node("monitor", monitor)
    workflow.add_node("analyze", change_analysis)
    workflow.add_node("fetch_context", context_fetcher)
    workflow.add_node("refactor", refactor_agent)
    workflow.add_node("validate", validator)
    workflow.add_node("report", reporter)
    
    # Define edges
    workflow.set_entry_point("monitor")
    
    # After monitoring, check if change detected
    workflow.add_conditional_edges(
        "monitor",
        lambda state: "fetch_context" if state.get("change_detected") else END,
    )
    
    workflow.add_edge("fetch_context", "analyze")
    workflow.add_edge("analyze", "refactor")
    workflow.add_edge("refactor", "validate")
    workflow.add_edge("validate", "report")
    workflow.add_edge("report", END)
    
    return workflow.compile()


if __name__ == "__main__":
    # Demo usage
    url = os.getenv("MONITOR_URL", "http://react-app:5173")
    api_url = os.getenv("CHANGEDETECTION_API_URL", "http://changedetection:5000")
    app = create_workflow(url, api_url)
    
    initial_state = {
        "url": url,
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
    
    print("Starting LangGraph workflow...")
    print(f"Monitoring: {url}")
    print(f"Using changedetection.io at: {api_url}")
    print("Press Ctrl+C to stop\n")
    
    try:
        while True:
            result = app.invoke(initial_state)
            initial_state = result
            time.sleep(10)  # Check every 10 seconds
    except KeyboardInterrupt:
        print("\n\nWorkflow stopped by user.")
