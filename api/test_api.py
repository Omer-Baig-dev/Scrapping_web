"""
Simple test script for the API.

Run this after starting the API server to test the endpoints.
"""

import requests
import json
import time

API_URL = "http://localhost:8000"

def test_health():
    """Test the health check endpoint."""
    print("Testing GET /...")
    response = requests.get(f"{API_URL}/")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()

def test_search_text():
    """Test search with text query."""
    print("Testing POST /search with text...")
    payload = {
        "text": "machine learning tutorial"
    }
    response = requests.post(
        f"{API_URL}/search",
        json=payload,
        headers={"Content-Type": "application/json"}
    )
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        results = response.json()
        print(f"Found {len(results['results'])} results")
        print("\nTop 3 results:")
        for i, result in enumerate(results['results'][:3], 1):
            print(f"{i}. {result['title']}")
            print(f"   URL: {result['url']}")
            print(f"   Claps: {result['claps']}, Similarity: {result['similarity']:.4f}")
            print()
    else:
        print(f"Error: {response.text}")
    print()

def test_search_keywords():
    """Test search with keywords."""
    print("Testing POST /search with keywords...")
    payload = {
        "keywords": ["python", "deep learning", "neural networks"]
    }
    response = requests.post(
        f"{API_URL}/search",
        json=payload,
        headers={"Content-Type": "application/json"}
    )
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        results = response.json()
        print(f"Found {len(results['results'])} results")
        print("\nTop 3 results:")
        for i, result in enumerate(results['results'][:3], 1):
            print(f"{i}. {result['title']}")
            print(f"   URL: {result['url']}")
            print(f"   Claps: {result['claps']}, Similarity: {result['similarity']:.4f}")
            print()
    else:
        print(f"Error: {response.text}")
    print()

if __name__ == "__main__":
    print("=" * 60)
    print("API Test Script")
    print("=" * 60)
    print(f"Testing API at: {API_URL}")
    print("Make sure the API server is running!")
    print("=" * 60)
    print()
    
    # Wait a bit for API to be ready
    print("Waiting for API to be ready...")
    max_retries = 30
    for i in range(max_retries):
        try:
            response = requests.get(f"{API_URL}/", timeout=2)
            if response.status_code == 200:
                print("API is ready!")
                break
        except requests.exceptions.RequestException:
            if i < max_retries - 1:
                print(f"Waiting... ({i+1}/{max_retries})")
                time.sleep(2)
            else:
                print("ERROR: API is not responding. Make sure it's running!")
                exit(1)
    
    print()
    test_health()
    test_search_text()
    test_search_keywords()
    
    print("=" * 60)
    print("Tests completed!")
    print("=" * 60)


