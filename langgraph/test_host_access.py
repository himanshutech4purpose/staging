#!/usr/bin/env python3
"""
Test script to verify host.docker.internal access from Docker containers.

Usage:
    docker-compose exec langgraph python test_host_access.py
    docker-compose exec changedetection python test_host_access.py
"""

import sys
import requests
import socket

def test_hostname_resolution(hostname):
    """Test if hostname resolves."""
    try:
        ip = socket.gethostbyname(hostname)
        print(f"✅ {hostname} resolves to: {ip}")
        return True
    except socket.gaierror as e:
        print(f"❌ {hostname} resolution failed: {e}")
        return False

def test_http_access(url, timeout=5):
    """Test HTTP access to URL."""
    try:
        response = requests.get(url, timeout=timeout)
        status = response.status_code
        if status == 200:
            print(f"✅ {url} - Status: {status}, Content length: {len(response.text)} bytes")
            return True
        elif status == 403:
            print(f"⚠️  {url} - Status: {status} (Connection works, but access denied. May need CORS/config changes)")
            print(f"   Response preview: {response.text[:100]}...")
            return True  # Connection works, just blocked
        elif status == 404:
            print(f"⚠️  {url} - Status: {status} (Service accessible, but path not found)")
            return True  # Connection works
        else:
            print(f"⚠️  {url} - Status: {status}, Content length: {len(response.text)} bytes")
            return True  # Connection works, just unexpected status
    except requests.exceptions.ConnectionError as e:
        print(f"❌ {url} - Connection failed: {e}")
        return False
    except requests.exceptions.Timeout:
        print(f"❌ {url} - Request timeout")
        return False
    except Exception as e:
        print(f"❌ {url} - Error: {e}")
        return False

def main():
    print("=" * 60)
    print("Testing host.docker.internal Access")
    print("=" * 60)
    
    # Test hostname resolution
    print("\n1. Testing hostname resolution:")
    hostname_ok = test_hostname_resolution("host.docker.internal")
    
    if not hostname_ok:
        print("\n⚠️  host.docker.internal not resolving. Check docker-compose.yml extra_hosts configuration.")
        sys.exit(1)
    
    # Test HTTP access to common ports
    print("\n2. Testing HTTP access:")
    urls_to_test = [
        "http://host.docker.internal:5173",  # React app
        "http://host.docker.internal:3000",  # Common dev port
        "http://react-app:5173",              # Docker network
    ]
    
    results = []
    for url in urls_to_test:
        result = test_http_access(url)
        results.append(result)
    
    # Summary
    print("\n" + "=" * 60)
    print("Summary:")
    print("=" * 60)
    
    # Count different result types
    successful_connections = sum(1 for r in results if r)
    total_tests = len(results)
    
    if successful_connections == total_tests:
        print("✅ All connections successful!")
        print("\n💡 Note: If you see 403 errors, the connection works but the service")
        print("   is blocking access. Check CORS settings or service configuration.")
    elif successful_connections > 0:
        print(f"⚠️  {successful_connections}/{total_tests} connections successful")
        print("\nFailed connections:")
        print("   - Check if the service is running on the host")
        print("   - Verify the port is accessible")
        print("   - Check docker-compose.yml extra_hosts configuration")
    else:
        print("❌ No connections successful. Check:")
        print("   - Are services running on the host?")
        print("   - Is the port accessible?")
        print("   - Check docker-compose.yml extra_hosts configuration")
    
    # Exit with 0 if at least some connections work (403 is still a connection)
    sys.exit(0 if successful_connections > 0 else 1)

if __name__ == "__main__":
    main()

