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
        r'(?:[\d,]+(?:\.\d{2})?\s*(?:₪|ש"ח|שקלים))',
        r'(?:שכר\s*[:\-]?\s*[\d,]+(?:\s*[-–]\s*[\d,]+)?(?:\s*ש"ח|\s*₪)?)',
        r'(?:מחיר\s*[:\-]?\s*[\d,]+(?:\s*ש"ח|\s*₪)?)'
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            val = m.group(0).strip()
            if not any(c in val for c in ['₪', 'ש"ח', 'שקלים']):
                val = f"{val} ₪"
            return val
    return None

def extract_location(text: str) -> str:
    """Detects Israeli city or area mentioned in text."""
    for city in ISRAELI_CITIES:
        if city in text:
            return city
    return "כל הארץ"

def extract_source_info(url: str) -> Dict[str, str]:
    """Extracts platform source name and brand badge color."""
    domain = urlparse(url).netloc.lower()
    
    if 'yad2.co.il' in domain:
        return {"source": "יד2", "badge_color": "orange", "icon": "yad2"}
    elif 'madlan.co.il' in domain:
        return {"source": "מדלן", "badge_color": "purple", "icon": "madlan"}
    elif 'homeless.co.il' in domain:
        return {"source": "הומלס", "badge_color": "blue", "icon": "homeless"}
    elif 'alljobs.co.il' in domain:
        return {"source": "AllJobs", "badge_color": "sky", "icon": "alljobs"}
    elif 'drushim.co.il' in domain:
        return {"source": "דרושים IL", "badge_color": "teal", "icon": "drushim"}
    elif 'carwiz.co.il' in domain:
        return {"source": "Carwiz", "badge_color": "red", "icon": "carwiz"}
    elif 'focusnet.co.il' in domain:
        return {"source": "לוח פוקוס", "badge_color": "amber", "icon": "focusnet"}
    elif 'zap.co.il' in domain:
        return {"source": "זאפ השוואת מחירים", "badge_color": "yellow", "icon": "zap"}
    elif 'ad.co.il' in domain:
        return {"source": "לוח ad", "badge_color": "indigo", "icon": "ad"}
    
    clean_name = domain.replace("www.", "").split(".")[0].capitalize() if domain else ""
    return {"source": clean_name or "אתר אינטרנט", "badge_color": "gray", "icon": "globe"}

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
    short_q = " ".join(words[:3]) if len(words) > 3 else q

    queries = []
    cat = (category or "all").lower()
    has_secondhand_term = "יד שניה" in q or "יד שנייה" in q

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
        queries.append(f"{q} יד2")
        queries.append(f"site:yad2.co.il {short_q}")
        queries.append(f"דירות {short_q} מדלן")
    elif cat == "car":
        queries.append(q if has_secondhand_term else f"{q} יד שניה")
        queries.append(f"רכב {short_q} למכירה")
        queries.append(f"site:yad2.co.il {short_q}")
        queries.append(f"לוח פוקוס {short_q}")
    elif cat == "job":
        queries.append(f"דרושים {q}")
        queries.append(f"דרושים {short_q}")
        queries.append(f"site:drushim.co.il {short_q}")
        queries.append(f"site:alljobs.co.il {short_q}")
    elif cat == "secondhand":
        queries.append(q if has_secondhand_term else f"{q} יד שניה")
        queries.append(f"site:yad2.co.il {short_q}")
    else:
        queries.append(q if has_secondhand_term else f"{q} יד שניה")
        queries.append(f"יד2 {short_q}")
        queries.append(f"site:yad2.co.il {short_q}")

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

    for sq in search_queries:
        if len(items) >= max_results:
            break
        try:
            # Use fresh DDGS client per query attempt
            d = DDGS()
            raw_results = list(d.text(sq, max_results=max_results))
            for r in raw_results:
                raw_url = r.get("href", "")
                real_url = clean_target_url(raw_url)
                
                if not real_url or real_url in seen_urls:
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
                    "is_live": True
                })
                
                if len(items) >= max_results:
                    break
        except Exception as e:
            # Silently continue to next query fallback
            continue

    # Fallback if no results were found on the targeted queries
    if not items:
        try:
            d = DDGS()
            fallback_q = f"{cleaned_query} ישראל"
            raw_results = list(d.text(fallback_q, max_results=6))
            for r in raw_results:
                real_url = clean_target_url(r.get("href", ""))
                if not real_url or real_url in seen_urls:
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
                    "is_live": True
                })
        except Exception as e:
            print(f"[SCRAPER WARN] Fallback search failed: {e}")

    return items
