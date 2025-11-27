#!/usr/bin/env python3
"""
Demo script for LangGraph scraper refactoring workflow.

This script demonstrates the agentic workflow that:
1. Monitors a web page for changes
2. Detects structural/price changes
3. Uses LLM to refactor scrapers automatically
4. Validates the updated scrapers
5. Generates reports

Usage:
    python demo.py [--url URL] [--interval SECONDS] [--runs N]
"""

import argparse
import os
import sys
import time
from workflow import create_workflow


def main():
    parser = argparse.ArgumentParser(description="LangGraph Scraper Refactoring Demo")
    parser.add_argument(
        "--url",
        default=os.getenv("MONITOR_URL", "http://react-app:5173"),
        help="URL to monitor (default: http://react-app:5173)"
    )
    parser.add_argument(
        "--api-url",
        default=os.getenv("CHANGEDETECTION_API_URL", "http://changedetection:5000"),
        help="changedetection.io API URL (default: http://changedetection:5000)"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=10,
        help="Check interval in seconds (default: 10)"
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=None,
        help="Number of monitoring cycles (default: infinite)"
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run once and exit (useful for testing)"
    )
    
    args = parser.parse_args()
    
    # Check if OpenAI API key is set (optional)
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  WARNING: OPENAI_API_KEY not set in environment.")
        print("   The workflow will use mock refactoring (no LLM calls).")
        print("   Set OPENAI_API_KEY to enable full LLM-based refactoring.\n")
    
    # Check if changedetection.io API key is set (optional)
    api_key = os.getenv("CHANGEDETECTION_API_KEY")
    if not api_key:
        print("⚠️  WARNING: CHANGEDETECTION_API_KEY not set.")
        print("   The workflow will work, but API authentication may be required.")
        print("   Get your API key from changedetection.io Settings > API\n")
    
    # Create workflow
    print("="*60)
    print("LangGraph Scraper Refactoring Demo")
    print("="*60)
    print(f"Monitoring URL: {args.url}")
    print(f"changedetection.io API: {args.api_url}")
    print(f"Check interval: {args.interval} seconds")
    print("="*60 + "\n")
    
    app = create_workflow(args.url, args.api_url)
    
    initial_state = {
        "url": args.url,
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
        "workflow_status": "monitoring"
    }
    
    run_count = 0
    
    try:
        while True:
            run_count += 1
            print(f"\n[Run #{run_count}] Checking for changes...")
            
            result = app.invoke(initial_state)
            initial_state = result
            
            if args.once:
                break
            
            if args.runs and run_count >= args.runs:
                print(f"\nCompleted {args.runs} monitoring cycles.")
                break
            
            time.sleep(args.interval)
            
    except KeyboardInterrupt:
        print("\n\nWorkflow stopped by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

