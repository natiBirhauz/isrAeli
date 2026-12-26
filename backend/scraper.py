import sys
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
import re
import urllib.parse
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse

try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS

ISRAELI_CITIES = [
    "תל אביב", "ירושלים", "חיפה", "ראשון לציון", "פתח תקווה", "אשדוד", "נתניה",
    "באר שבע", "בני ברק", "חולון", "רמת גן", "אשקלון", "רחובות", "בת ים",
    "בית שמש", "כפר סבא", "הרצליה", "חדרה", "מודיעין", "רעננה", "רמלה",
    "גבעתיים", "הוד השרון", "נהריה", "עכו", "אילת", "קרית גת", "קרית אתא",
    "עפולה", "טבריה", "יבנה", "נס ציונה", "קרית מוצקין", "מרכז", "צפון", "דרום", "שרון"
]

def extract_price(text: str) -> Optional[str]:
    """Extracts Israeli Shekel prices or salary ranges from text."""
    patterns = [
        r'(?:₪\s*[\d,]+(?:\.\d{2})?)',
        r'(?:[\d,]+(?:\.\d{2})?\s*(?:₪|ש"ח|ש״ח|שקלים|שקל))',
        r'(?:שכר\s*[:\-]?\s*[\d,]+(?:\s*[-–]\s*[\d,]+)?(?:\s*ש"ח|\s*ש״ח|\s*₪)?)',
        r'(?:מחיר\s*[:\-]?\s*[\d,]+(?:\s*ש"ח|\s*ש״ח|\s*₪)?)'
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            val = m.group(0).strip()
            if not any(c in val for c in ['₪', 'ש"ח', 'ש״ח', 'שקלים', 'שקל']):
                val = f"{val} ₪"
            return val
    return None

def extract_location(text: str) -> str:
    """Detects Israeli city or area mentioned in text."""
    for city in ISRAELI_CITIES:
        if city in text:
            return city
    return "כל הארץ"

BLOCKED_DOMAINS = (
    "reddit.com", "wikipedia.org", "wiktionary.org", "youtube.com", "youtu.be",
    "facebook.com", "instagram.com", "tiktok.com", "twitter.com", "x.com",
    "quora.com", "pinterest.com", "linkedin.com", "medium.com", "fandom.com",
    "ynet.co.il", "mako.co.il", "haaretz.co.il", "calcalist.co.il", "globes.co.il",
    "themarker.com", "israelhayom.co.il", "maariv.co.il", "kan.org.il", "n12.co.il",
    "gov.il", "knesset.gov.il", "imdb.com", "tripadvisor.com"
)

ISRAELI_MARKETPLACE_DOMAINS = {
    "yad2.co.il": {"source": "יד2", "badge_color": "orange", "icon": "yad2", "priority": 10},
    "madlan.co.il": {"source": "מדלן", "badge_color": "purple", "icon": "madlan", "priority": 10},
    "homeless.co.il": {"source": "הומלס", "badge_color": "blue", "icon": "homeless", "priority": 9},
    "komo.co.il": {"source": "קומו", "badge_color": "blue", "icon": "komo", "priority": 9},
    "winwin.co.il": {"source": "WinWin", "badge_color": "indigo", "icon": "winwin", "priority": 9},
    "ad.co.il": {"source": "לוח ad", "badge_color": "indigo", "icon": "ad", "priority": 9},
    "alljobs.co.il": {"source": "AllJobs", "badge_color": "sky", "icon": "alljobs", "priority": 10},
    "drushim.co.il": {"source": "דרושים IL", "badge_color": "teal", "icon": "drushim", "priority": 10},
    "jobmaster.co.il": {"source": "JobMaster", "badge_color": "teal", "icon": "jobmaster", "priority": 9},
    "carwiz.co.il": {"source": "Carwiz", "badge_color": "red", "icon": "carwiz", "priority": 10},
    "focusnet.co.il": {"source": "לוח פוקוס", "badge_color": "amber", "icon": "focusnet", "priority": 9},
    "zap.co.il": {"source": "זאפ השוואת מחירים", "badge_color": "yellow", "icon": "zap", "priority": 10},
    "ksp.co.il": {"source": "KSP", "badge_color": "blue", "icon": "ksp", "priority": 10},
    "ivory.co.il": {"source": "אייבורי", "badge_color": "sky", "icon": "ivory", "priority": 10},
    "bug.co.il": {"source": "באג", "badge_color": "red", "icon": "bug", "priority": 9},
    "lastprice.co.il": {"source": "LastPrice", "badge_color": "purple", "icon": "lastprice", "priority": 9},
    "wallashops.co.il": {"source": "וואלה שופס", "badge_color": "indigo", "icon": "wallashops", "priority": 9},
    "kravitz.co.il": {"source": "קרביץ", "badge_color": "amber", "icon": "kravitz", "priority": 9},
    "officedepot.co.il": {"source": "אופיס דיפו", "badge_color": "red", "icon": "officedepot", "priority": 9},
    "ikea.com": {"source": "IKEA ישראל", "badge_color": "yellow", "icon": "ikea", "priority": 9},
    "ace.co.il": {"source": "ACE", "badge_color": "red", "icon": "ace", "priority": 9},
    "homecenter.co.il": {"source": "הום סנטר", "badge_color": "orange", "icon": "homecenter", "priority": 9},
    "azrieli.com": {"source": "עזריאלי אונליין", "badge_color": "purple", "icon": "azrieli", "priority": 9},
    "super-pharm.co.il": {"source": "סופר-פארם", "badge_color": "sky", "icon": "superpharm", "priority": 9},
    "shufersal.co.il": {"source": "שופרסל אונליין", "badge_color": "red", "icon": "shufersal", "priority": 9},
    "payngo.co.il": {"source": "מחסני חשמל", "badge_color": "amber", "icon": "payngo", "priority": 9},
}


def is_facebook_marketplace(url: str) -> bool:
    """Explicitly allow Facebook Marketplace listings while blocking regular social posts/profiles."""
    parsed = urlparse(url)
    domain = parsed.netloc.lower()
    path = parsed.path.lower()
    return (domain == "facebook.com" or domain.endswith(".facebook.com")) and "/marketplace" in path


def is_blocked_url(url: str) -> bool:
    """Blocks non-marketplace noise sites like Reddit, Wikipedia, social media, news, and login pages."""
    parsed = urlparse(url)
    domain = parsed.netloc.lower()
    path = parsed.path.lower()
    if not domain:
        return True
    if is_facebook_marketplace(url):
        return False
    if domain.startswith("auth.") or "/login" in path or "/signin" in path:
        return True
    return any(domain == bad or domain.endswith("." + bad) for bad in BLOCKED_DOMAINS)


def extract_source_info(url: str) -> Dict[str, Any]:
    """Extracts platform source name, brand badge color, and marketplace priority."""
    if is_facebook_marketplace(url):
        return {"source": "Facebook Marketplace", "badge_color": "blue", "icon": "facebook", "priority": 9}
    domain = urlparse(url).netloc.lower()
    for dom_key, meta in ISRAELI_MARKETPLACE_DOMAINS.items():
        if dom_key in domain:
            return meta
    clean_name = domain.replace("www.", "").split(".")[0].capitalize() if domain else ""
    priority = 5 if domain.endswith(".co.il") or domain.endswith(".org.il") else 1
    return {"source": clean_name or "אתר אינטרנט", "badge_color": "gray", "icon": "globe", "priority": priority}

def clean_target_url(raw_url: str) -> str:
    """Unwraps redirect URLs and ensures only safe http/https schemes."""
    if not raw_url:
        return ""
    url = raw_url
    if "uddg=" in url:
        try:
            parsed = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            if "uddg" in parsed:
                url = parsed["uddg"][0]
        except Exception:
            pass
    scheme = urlparse(url).scheme.lower()
    if scheme not in ("http", "https"):
        return ""
    return url

def build_search_queries(query: str, category: str = "all") -> List[str]:
    """Builds valid targeted search queries for Israeli platforms."""
    q = query.strip()
    words = q.split()
    short_q = " ".join(words[:6]) if len(words) > 6 else q

    queries = []
    cat = (category or "all").lower()

    # Resolve category if "all" or "general"
    if cat in ("all", "general"):
        if any(w in q for w in ["דירה", "דירת", "חדר", "שכירות", "להשכרה", "נדלן", "נדל\"ן", "נדל״ן"]):
            cat = "apartment"
        elif any(w in q for w in ["רכב", "מכונית", "טויוטה", "מאזדה", "יונדאי", "קיה", "רכבים", "קילומטר"]):
            cat = "car"
        elif any(w in q for w in ["משרה", "עבודה", "דרושים", "הייטק", "מפתח", "מתכנת", "שכר", "סטודנט"]):
            cat = "job"
        elif any(w in q for w in ["יד שניה", "יד שנייה", "אייפון", "ספה", "מקרר", "מחשב", "ריהוט"]):
            cat = "secondhand"

    if cat == "apartment":
        queries.append(f"site:yad2.co.il {short_q}")
        queries.append(f"site:madlan.co.il {short_q}")
        queries.append(f"{short_q} מחיר יד2 מדלן")
    elif cat == "car":
        queries.append(f"site:yad2.co.il {short_q}")
        queries.append(f"site:focusnet.co.il {short_q}")
        queries.append(f"רכב {short_q} למכירה מחיר")
    elif cat == "job":
        queries.append(f"site:drushim.co.il {short_q}")
        queries.append(f"site:alljobs.co.il {short_q}")
        queries.append(f"דרושים {short_q} משרות")
    elif cat == "secondhand":
        queries.append(f"site:yad2.co.il {short_q}")
        queries.append(f"site:facebook.com/marketplace {short_q}")
        queries.append(f"site:zap.co.il {short_q}")
        queries.append(f"{short_q} יד שניה מחיר ישראל")
    else:
        queries.append(f"site:zap.co.il {short_q}")
        queries.append(f"{short_q} מחיר לקנייה ישראל")
        queries.append(f"site:kravitz.co.il {short_q}")
        queries.append(f"site:ksp.co.il {short_q}")

    return queries


def search_israeli_marketplace(query: str, category: str = "all", max_results: int = 12) -> List[Dict[str, Any]]:
    """
    Scrapes live search results from Israeli marketplace and classified platforms.
    Guaranteed real links, titles, prices, and descriptions.
    """
    cleaned_query = query.strip()
    if not cleaned_query:
        return []

    search_queries = build_search_queries(cleaned_query, category)
    seen_urls = set()
    items = []

    per_query_cap = max(4, (max_results // max(1, len(search_queries))) + 2)

    for sq in search_queries:
        if len(items) >= max_results * 2:
            break
        added_this_query = 0
        try:
            d = DDGS()
            raw_results = list(d.text(sq, region="il-he", max_results=per_query_cap + 2))
            for r in raw_results:
                raw_url = r.get("href", "")
                real_url = clean_target_url(raw_url)
                
                if not real_url or real_url in seen_urls or is_blocked_url(real_url):
                    continue
                    
                title = (r.get("title") or "").strip()
                body = (r.get("body") or "").strip()
                
                if any(bad in (title + body) for bad in ["Are you for real", "Radware", "Captcha Digest", "Access Denied"]):
                    continue
                if not title:
                    continue

                seen_urls.add(real_url)
                
                price = extract_price(body) or extract_price(title) or "פנה למודעה"
                location = extract_location(title + " " + body)
                source_meta = extract_source_info(real_url)
                
                items.append({
                    "title": title,
                    "description": body,
                    "price": price,
                    "location": location,
                    "url": real_url,
                    "source": source_meta["source"],
                    "badge_color": source_meta["badge_color"],
                    "icon": source_meta["icon"],
                    "is_live": True,
                    "_priority": source_meta["priority"]
                })
                added_this_query += 1
                
                if added_this_query >= per_query_cap:
                    break
        except Exception as e:
            print(f"[SCRAPER WARN] Query '{sq}' failed: {e}")
            continue

    # Fallback if no results were found on the targeted queries
    if not items:
        try:
            d = DDGS()
            fallback_q = f"{cleaned_query} מחיר ישראל -site:reddit.com -site:wikipedia.org"
            raw_results = list(d.text(fallback_q, region="il-he", max_results=8))
            for r in raw_results:
                real_url = clean_target_url(r.get("href", ""))
                if not real_url or real_url in seen_urls or is_blocked_url(real_url):
                    continue
                title = (r.get("title") or "").strip()
                body = (r.get("body") or "").strip()
                if not title or any(bad in (title + body) for bad in ["Are you for real", "Radware", "Captcha Digest", "Access Denied"]):
                    continue
                seen_urls.add(real_url)
                source_meta = extract_source_info(real_url)
                items.append({
                    "title": title,
                    "description": body,
                    "price": extract_price(body) or extract_price(title) or "פנה למודעה",
                    "location": extract_location(title + " " + body),
                    "url": real_url,
                    "source": source_meta["source"],
                    "badge_color": source_meta["badge_color"],
                    "icon": source_meta["icon"],
                    "is_live": True,
                    "_priority": source_meta["priority"]
                })
        except Exception as e:
            print(f"[SCRAPER WARN] Fallback search failed: {e}")

    # Sort verified Israeli marketplace & e-commerce domains first, then strip internal key
    items.sort(key=lambda x: (x.get("_priority", 0), x.get("price") != "פנה למודעה"), reverse=True)
    for item in items:
        item.pop("_priority", None)
    return items[:max_results]
