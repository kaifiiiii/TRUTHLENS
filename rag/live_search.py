import os
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()
_client = TavilyClient(api_key=os.environ.get("TAVILY_API_KEY"))


def live_search(claim: str, max_results: int = 3):
    """
    Searches the live web for the given claim using Tavily.

    Returns a dict:
        - success: bool
        - results: list of evidence dicts (same shape as ChromaDB evidence,
          but tagged source_type="live_search")
        - error: str or None
    """
    try:
        response = _client.search(
            query=claim,
            max_results=max_results,
            search_depth="basic"
        )

        results = []
        for item in response.get("results", []):
            results.append({
                "title": item.get("title", "Untitled"),
                "source": item.get("url", "").split("/")[2] if item.get("url") else "Unknown",
                "date": "N/A",
                "url": item.get("url", ""),
                "category": "live_search",
                "content": item.get("content", "")[:500],
                "source_type": "live_search"
            })

        return {"success": True, "results": results, "error": None}

    except Exception as e:
        return {"success": False, "results": [], "error": "Live search failed: " + str(e)}


if __name__ == "__main__":
    test_claim = "Did NASA find water on the moon?"
    result = live_search(test_claim)

    if result["success"]:
        print(f"Found {len(result['results'])} live results:\n")
        for r in result["results"]:
            print("Title:", r["title"])
            print("Source:", r["source"])
            print("URL:", r["url"])
            print("Content snippet:", r["content"][:150])
            print()
    else:
        print("Failed:", result["error"])