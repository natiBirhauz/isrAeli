import sys
import time

# Ensure UTF-8 stdout on Windows to prevent UnicodeEncodeError on Hebrew prints
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
from typing import List, Dict, Any, Literal
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .scraper import search_israeli_marketplace
from .ai_engine import (
    parse_query_offline,
    get_ai_market_summary,
    GEMINI_API_KEY,
    GROQ_API_KEY,
)

CATEGORY_HE_MAP = {
    "apartment": "נדל״ן ודירות",
    "car": "רכבים",
    "job": "דרושים ומשרות",
    "secondhand": "יד שנייה ומוצרים",
    "general": "כללי",
    "all": "הכל",
}

# In-memory 5-minute TTL cache to speed up repeated searches & avoid DDGS rate limits
SEARCH_CACHE: Dict[str, tuple] = {}
SEARCH_CACHE_TTL_SEC = 300

# --- Pydantic Data Models ---
class ScrapedItem(BaseModel):
    title: str
    description: str
    price: str
    location: str
    url: str
    source: str
    badge_color: str
    icon: str
    is_live: bool = True

class SearchResponse(BaseModel):
    query: str
    category: str
    category_he: str
    filters: Dict[str, Any]
    ai_summary: str
    total_results: int
    results: List[ScrapedItem]

# --- App Initialization ---
app = FastAPI(
    title="ישראלi API - Real Israeli Marketplace Search",
    version="2.0",
    description="מנוע חיפוש חכם ואמיתי ללוחות בישראל (יד2, מדלן, דרושים ועוד) עם AI חופשי ללא צורך במפתחות או התחברות."
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {
        "status": "online",
        "app": "ישראלi - Real Search Engine",
        "version": app.version,
        "free_tier_providers": {
            "gemini_free_tier": bool(GEMINI_API_KEY),
            "groq_free_tier": bool(GROQ_API_KEY),
            "local_nlp_engine": True
        }
    }

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "israeli-bot-backend"}

@app.get("/suggest")
def get_suggestions():
    """Returns popular Israeli search suggestions across categories."""
    return {
        "suggestions": [
            {"label": "דירת 3 חדרים להשכרה בתל אביב", "category": "apartment", "icon": "🏠"},
            {"label": "דירת גן למכירה בחיפה", "category": "apartment", "icon": "🏢"},
            {"label": "טויוטה קורולה יד שניה", "category": "car", "icon": "🚗"},
            {"label": "מאזדה 3 2020 במצב מעולה", "category": "car", "icon": "🚘"},
            {"label": "מפתח פייתון ג'וניור היברידי", "category": "job", "icon": "💼"},
            {"label": "מנהל/ת שיווק דיגיטלי במרכז", "category": "job", "icon": "📈"},
            {"label": "אייפון 15 פרו יד שניה", "category": "secondhand", "icon": "📱"},
            {"label": "סלון פינתי במצב מעולה", "category": "secondhand", "icon": "🛋️"}
        ]
    }

@app.get("/search", response_model=SearchResponse)
def search(
    q: str = Query(..., min_length=1, max_length=200, description="שאילתת החיפוש בעברית"),
    category: Literal["all", "apartment", "car", "job", "secondhand"] = Query(
        "all", description="קטגוריה מבוקשת (all, apartment, car, job, secondhand)"
    )
):
    query_text = (q or "").strip()
    if not query_text:
        raise HTTPException(status_code=400, detail="שאילתת החיפוש אינה יכולה להיות ריקה.")

    print(f"\n[API] Received search query: '{query_text}' | Category: '{category}'")

    cache_key = f"{category}:{query_text.lower()}"
    cached = SEARCH_CACHE.get(cache_key)
    if cached and (time.time() - cached[0]) < SEARCH_CACHE_TTL_SEC:
        print(f"[API] Cache hit for '{cache_key}'")
        return cached[1]

    # 1. Parse intent and extract filters using Zero-Key NLP engine
    detected_cat, filters = parse_query_offline(query_text)
    
    # Determine effective category and matching Hebrew label
    effective_cat = category if category and category != "all" else detected_cat
    category_he = CATEGORY_HE_MAP.get(effective_cat, filters.get("category_he", "הכל"))

    # 2. Scrape live, real listings from Israeli marketplaces (Yad2, Madlan, Drushim, etc.)
    scraped_results = search_israeli_marketplace(query=query_text, category=effective_cat, max_results=14)
    print(f"[API] Retrieved {len(scraped_results)} live results for '{query_text}'")

    # 3. Generate market insight summary via Free Multi-Tier AI
    ai_summary = get_ai_market_summary(query_text, effective_cat, scraped_results)

    # 4. Construct validated response
    response_data = SearchResponse(
        query=query_text,
        category=effective_cat,
        category_he=category_he,
        filters=filters,
        ai_summary=ai_summary,
        total_results=len(scraped_results),
        results=[ScrapedItem(**item) for item in scraped_results]
    )

    if scraped_results:
        if len(SEARCH_CACHE) > 200:
            SEARCH_CACHE.clear()
        SEARCH_CACHE[cache_key] = (time.time(), response_data)

    return response_data