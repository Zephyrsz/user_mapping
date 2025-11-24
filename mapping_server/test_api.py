"""
Test script for FastAPI endpoints.
"""

import requests
import json

BASE_URL = "http://localhost:8000"


def test_health_check():
    """Test health check endpoint."""
    print("Testing health check endpoint...")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()


def test_get_machine_list(email: str):
    """Test GET machine list endpoint."""
    print(f"Testing GET machine list for email: {email}...")
    response = requests.get(f"{BASE_URL}/api/v1/user-map/machine-list", params={"email": email})
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()


def test_post_machine_list(email: str):
    """Test POST machine list endpoint."""
    print(f"Testing POST machine list for email: {email}...")
    response = requests.post(
        f"{BASE_URL}/api/v1/user-map/machine-list",
        json={"email": email}
    )
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()


if __name__ == "__main__":
    import sys
    
    # Test health check
    test_health_check()
    
    # Test with email from command line or use default
    email = sys.argv[1] if len(sys.argv) > 1 else "user@example.com"
    
    # Test GET endpoint
    test_get_machine_list(email)
    
    # Test POST endpoint
    test_post_machine_list(email)
    
    print("✅ All tests completed!")

