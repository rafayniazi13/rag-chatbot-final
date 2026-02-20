#!/usr/bin/env python3
"""
Evaluation script for RAG system.
Tests retrieval accuracy, precision, and latency.
"""

import sys
import time
import requests
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

API_URL = "http://localhost:8000"

TEST_QUERIES = [
    {
        "query": "How do I authenticate with the API?",
        "expected_keywords": ["api", "key", "authentication"],
        "category": "API Usage",
    },
    {
        "query": "How do I deploy using Docker?",
        "expected_keywords": ["docker", "deployment", "container"],
        "category": "Deployment",
    },
    {
        "query": "How do I configure the database?",
        "expected_keywords": ["database", "config", "connection"],
        "category": "Configuration",
    },
    {
        "query": "Why am I getting a 401 error?",
        "expected_keywords": ["401", "authentication", "unauthorized"],
        "category": "Troubleshooting",
    },
    {
        "query": "How do I upload a document?",
        "expected_keywords": ["upload", "document", "file"],
        "category": "API Usage",
    },
]


def test_api_health():
    print("Testing API health...")
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        if response.status_code == 200:
            print(f"✓ API is healthy: {response.json()}")
            return True
        else:
            print(f"✗ API returned {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ API unreachable: {e}")
        return False


def create_test_user():
    print("\nCreating test user...")
    try:
        response = requests.post(
            f"{API_URL}/admin/users",
            json={"email": "test@eval.com", "rate_limit_per_min": 100},
        )
        if response.status_code == 200:
            result = response.json()
            print(f"✓ Test user created: {result['user_id']}")
            return result["api_key"]
        else:
            print(f"Note: User may already exist (status {response.status_code})")
            return None
    except Exception as e:
        print(f"✗ Failed to create user: {e}")
        return None


def upload_test_document(api_key):
    print("\nUploading test document...")
    
    test_doc = """
    # RAG System Documentation
    
    ## API Authentication
    To authenticate with the API, include your API key in the X-API-Key header.
    All requests must include a valid API key.
    If you receive a 401 error, check that your API key is correct.
    
    ## Deployment
    Deploy the system using Docker:
    1. Build the Docker image
    2. Run the container with environment variables
    3. Map port 8000 to your host
    
    ## Database Configuration
    Configure the database by setting DATABASE_URL in your environment.
    The system supports SQLite and PostgreSQL.
    Connection pooling is enabled by default.
    
    ## Document Upload
    Upload documents via the /api/upload endpoint.
    Supported formats: PDF, TXT, DOCX.
    Maximum file size: 50MB.
    """
    
    temp_file = Path("test_doc.txt")
    temp_file.write_text(test_doc)
    
    try:
        with open(temp_file, "rb") as f:
            files = {"file": ("test_doc.txt", f, "text/plain")}
            headers = {"X-API-Key": api_key}
            
            response = requests.post(
                f"{API_URL}/api/upload",
                files=files,
                headers=headers,
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"✓ Document uploaded: {result['chunks_created']} chunks")
                return True
            else:
                print(f"✗ Upload failed: {response.status_code} - {response.text}")
                return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False
    finally:
        if temp_file.exists():
            temp_file.unlink()


def evaluate_query(api_key, test_case):
    query = test_case["query"]
    expected_keywords = test_case["expected_keywords"]
    
    headers = {"X-API-Key": api_key, "Content-Type": "application/json"}
    payload = {"question": query}
    
    start = time.time()
    
    try:
        response = requests.post(
            f"{API_URL}/api/chat",
            json=payload,
            headers=headers,
            timeout=30,
        )
        
        latency = (time.time() - start) * 1000
        
        if response.status_code != 200:
            return {
                "success": False,
                "error": f"HTTP {response.status_code}",
                "latency": latency,
            }
        
        result = response.json()
        answer = result["answer"].lower()
        
        keywords_found = sum(1 for kw in expected_keywords if kw.lower() in answer)
        relevance = keywords_found / len(expected_keywords)
        
        return {
            "success": True,
            "confidence": result.get("confidence", "unknown"),
            "relevance": relevance,
            "latency": latency,
            "num_chunks": result.get("num_chunks", 0),
            "refused": "no documents" in answer or "not found" in answer,
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "latency": (time.time() - start) * 1000,
        }


def run_evaluation(api_key):
    print("\n" + "=" * 60)
    print("Running Evaluation Tests")
    print("=" * 60)
    
    results = []
    latencies = []
    
    for i, test_case in enumerate(TEST_QUERIES, 1):
        print(f"\nTest {i}/{len(TEST_QUERIES)}: {test_case['category']}")
        print(f"Query: {test_case['query']}")
        
        result = evaluate_query(api_key, test_case)
        results.append(result)
        
        if result["success"]:
            print(f"  ✓ Success")
            print(f"    Confidence: {result['confidence']}")
            print(f"    Relevance: {result['relevance']:.0%}")
            print(f"    Latency: {result['latency']:.0f}ms")
            print(f"    Chunks: {result['num_chunks']}")
            if result["refused"]:
                print(f"    ⚠ System refused to answer")
            latencies.append(result["latency"])
        else:
            print(f"  ✗ Failed: {result['error']}")
        
        time.sleep(0.5)
    
    print("\n" + "=" * 60)
    print("Evaluation Summary")
    print("=" * 60)
    
    successful = [r for r in results if r["success"]]
    refused = [r for r in successful if r.get("refused")]
    
    print(f"\nTest Results:")
    print(f"  Total queries: {len(results)}")
    print(f"  Successful: {len(successful)}")
    print(f"  Failed: {len(results) - len(successful)}")
    print(f"  Refused: {len(refused)}")
    
    if successful:
        avg_relevance = sum(r["relevance"] for r in successful) / len(successful)
        print(f"\nRelevance:")
        print(f"  Average: {avg_relevance:.1%}")
    
    if latencies:
        latencies.sort()
        print(f"\nLatency:")
        print(f"  Average: {sum(latencies)/len(latencies):.0f}ms")
        print(f"  p50: {latencies[len(latencies)//2]:.0f}ms")
        print(f"  p95: {latencies[int(len(latencies)*0.95)]:.0f}ms")
        print(f"  Max: {max(latencies):.0f}ms")
    
    print("\n" + "=" * 60)


def main():
    if not test_api_health():
        print("\n❌ API is not running. Start it first:")
        print("   uvicorn app.main:app --reload")
        return 1
    
    api_key = create_test_user()
    if not api_key:
        print("\n⚠ Using existing test user")
        print("Enter API key for testing:")
        api_key = input().strip()
        if not api_key:
            print("❌ No API key provided")
            return 1
    
    if not upload_test_document(api_key):
        print("\n❌ Failed to upload test document")
        return 1
    
    run_evaluation(api_key)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
