import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

from fastapi.testclient import TestClient
from backend.main import app

def test_api():
    client = TestClient(app)

    print("1. Testing Root endpoint '/'...")
    resp = client.get("/")
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}"
    data = resp.json()
    print("   Status:", data.get("status"))
    print("   Version:", data.get("version"))
    print("   Free Tier Providers:", data.get("free_tier_providers"))

    print("\n2. Testing Health check '/health'...")
    resp = client.get("/health")
    assert resp.status_code == 200
    print("   Health:", resp.json())

    print("\n3. Testing Suggestions endpoint '/suggest'...")
    resp = client.get("/suggest")
    assert resp.status_code == 200
    suggestions = resp.json().get("suggestions", [])
    print(f"   Suggestions count: {len(suggestions)}")
    assert len(suggestions) > 0

    print("\n4. Testing Real Search endpoint '/search?q=דירת 3 חדרים תל אביב'...")
    resp = client.get("/search?q=דירת 3 חדרים תל אביב")
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    search_data = resp.json()
    print(f"   Query: {search_data.get('query')}")
    print(f"   Category: {search_data.get('category')} ({search_data.get('category_he')})")
    print(f"   AI Summary: {search_data.get('ai_summary')[:100]}...")
    print(f"   Total results found: {search_data.get('total_results')}")
    assert search_data.get("total_results") > 0
    first_item = search_data["results"][0]
    print(f"   Sample item: [{first_item['source']}] {first_item['title']}")
    print(f"   Sample URL: {first_item['url']}")
    print(f"   Sample Price: {first_item['price']}")
    assert first_item["url"].startswith("http")

    print("\n5. Testing Car Search endpoint '/search?q=טויוטה קורולה'...")
    resp = client.get("/search?q=טויוטה קורולה")
    assert resp.status_code == 200
    car_data = resp.json()
    print(f"   Total car results: {car_data.get('total_results')}")
    assert car_data.get("total_results") > 0

    print("\n🎉 ALL BACKEND TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    test_api()
