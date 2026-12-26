import os
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
import json
import re
import urllib.request
import urllib.error
from typing import Dict, Any, List, Optional, Tuple

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# --- Zero-Key Rule-Based Hebrew Intent Parser ---
def parse_query_offline(query: str) -> Tuple[str, Dict[str, Any]]:
    """
    100% offline, zero-key NLP parser for Hebrew search queries.
    Extracts category and search filters.
    """
    q = query.lower()
    
    # 1. Real estate / דירות (avoid generic "למכירה" which also applies to cars/secondhand)
    if any(w in q for w in ["דירה", "דירת", "חדר", "חדרים", "שכירות", "להשכרה", "נדלן", "נדל\"ן", "נדל״ן", "פנטהאוז", "קרקע", "בית פרטי"]):
        category = "apartment"
        rooms_m = re.search(r'(\d+(?:\.5)?)\s*חדר', q)
        price_m = re.search(r'(?:עד|בסביבות|סביב)?\s*([\d,]+)\s*(?:₪|ש"ח|ש״ח|שקל)', q)
        action = "להשכרה" if "להשכרה" in q or "שכירות" in q else ("למכירה" if "למכירה" in q else "הכל")
        return category, {
            "rooms": rooms_m.group(1) if rooms_m else None,
            "max_price": price_m.group(1) if price_m else None,
            "action": action,
            "category_he": "נדל״ן ודירות"
        }

    # 2. Vehicles / רכב
    if any(w in q for w in ["רכב", "מכונית", "טויוטה", "מאזדה", "יונדאי", "קיה", "הונדה", "סקודה", "במוו", "מרצדס", "טסלה", "קילומטר", "אוטו", "יד 2 רכב"]):
        category = "car"
        year_m = re.search(r'(20\d\d|19\d\d)', q)
        price_m = re.search(r'(?:עד|בסביבות|סביב)?\s*([\d,]+)\s*(₪|ש"ח|ש״ח|שקל|אלף)', q)
        max_price = None
        if price_m:
            raw_num = price_m.group(1).replace(",", "")
            if raw_num.isdigit():
                val = int(raw_num) * (1000 if price_m.group(2) == "אלף" else 1)
                max_price = f"{val:,}"
        return category, {
            "year": year_m.group(1) if year_m else None,
            "max_price": max_price,
            "category_he": "רכבים"
        }

    # 3. Jobs / דרושים
    if any(w in q for w in ["משרה", "עבודה", "דרושים", "הייטק", "מפתח", "מתכנת", "ג'וניור", "בכיר", "שכר", "סטודנט", "חלקי", "מלאה"]):
        category = "job"
        job_type = "משרה חלקית" if "חלקית" in q else ("משרת סטודנט" if "סטודנט" in q else ("היברידי" if "היברידי" in q else "משרה מלאה"))
        return category, {
            "job_type": job_type,
            "category_he": "דרושים ומשרות"
        }

    # 4. Marketplace / יד שנייה
    if any(w in q for w in ["יד שניה", "יד שנייה", "אייפון", "סמסונג", "ספה", "מקרר", "מחשב", "ריהוט", "שולחן", "טלפון", "טאבלט", "פלייסטיישן"]):
        category = "secondhand"
        return category, {
            "category_he": "יד שנייה ומוצרים"
        }

    return "general", {"category_he": "כללי"}


def generate_local_market_summary(query: str, category: str, results: List[Dict[str, Any]]) -> str:
    """
    Zero-key rule-based Israeli market synthesizer.
    Generates intelligent Hebrew analysis when external LLMs are not configured.
    """
    count = len(results)
    if count == 0:
        return f"לא נמצאו מודעות פעילות ישירות עבור '{query}'. מומלץ לנסח את החיפוש בצורה רחבה יותר או לבדוק שמות ערים ודגמים נוספים."

    # Extract price points
    prices = []
    sources = set()
    for r in results:
        p_str = r.get("price", "")
        sources.add(r.get("source", "לוחות ישראל"))
        nums = re.findall(r'[\d,]+', p_str.replace("₪", "").replace("ש\"ח", ""))
        for n in nums:
            clean_num = n.replace(",", "")
            if clean_num.isdigit() and int(clean_num) > 100:
                prices.append(int(clean_num))

    sources_text = " ו-".join(list(sources)[:3])
    
    if category == "apartment":
        if prices:
            min_p = min(prices)
            max_p = max(prices)
            return (
                f"סרקנו {count} מודעות נדל״ן עדכניות מתוך {sources_text}. "
                f"טווח המחירים שזוהה נע בין {min_p:,} ₪ ל-{max_p:,} ₪. "
                f"טיפ של ישראלi: בידקו היטב האם דמי הניהול, הארנונה ותאריך הכניסה תואמים את התוכניות שלכם."
            )
        return f"נמצאו {count} מודעות נדל״ן רלוונטיות מתוך {sources_text}. מומלץ ליצור קשר ישיר עם המפרסמים לתיאום ביקור ולבדיקת פרטי הנכס."

    elif category == "car":
        if prices:
            avg_p = sum(prices) // len(prices)
            return (
                f"סרקנו {count} הצעות רכב פעילות מתוך {sources_text}. "
                f"המחיר הממוצע שזוהה עבור החיפוש עומד על כ-{avg_p:,} ₪. "
                f"טיפ של ישראלi: בידקו תמיד היסטוריית טיפולים, קילומטראז' מקורי ובצעו בדיקת קנייה במכון מורשה."
            )
        return f"אותרו {count} רכבים פעילים מתוך {sources_text}. הקליקו על המודעות כדי לבדוק שנת ייצור, קילומטראז' ומצב מכאני."

    elif category == "job":
        return (
            f"איתרנו {count} משרות פעילות ממקורות מובילים בישראל כגון {sources_text}. "
            f"מומלץ לבדוק את דרישות הניסיון הספציפיות, תנאי העבודה (היברידי / מהמשרד) ולהגיש מועמדות בהקדם."
        )

    else:
        if prices:
            min_p = min(prices)
            return (
                f"אותרו {count} תוצאות אמיתיות מתוך {sources_text} החל מ-{min_p:,} ₪. "
                f"הקליקו על 'לצפייה במודעה' למעבר ישיר לעמוד המוצר המקורי ברשת."
            )
        return f"נמצאו {count} תוצאות עדכניות ברשת הישראלית מתוך {sources_text}. תוכלו לפתוח כל מודעה ישירות בקישור המצורף."


# --- Tier 1: Google Gemini Free Tier ---
def call_gemini_summary(query: str, category: str, results: List[Dict[str, Any]]) -> Optional[str]:
    """Generates Hebrew market insights via Google Gemini Free Tier."""
    if not GEMINI_API_KEY:
        return None

    simplified_results = [
        {"title": r.get("title"), "price": r.get("price"), "location": r.get("location"), "source": r.get("source")}
        for r in results[:6]
    ]

    prompt = (
        f"אתה עוזר החיפוש החכם של 'ישראלi'. "
        f"המשתמש חיפש: '{query}' (קטגוריה: {category}). "
        f"להלן רשימת תוצאות אמיתיות שנסרקו הרגע מלוחות ישראליים: {json.dumps(simplified_results, ensure_ascii=False)}. "
        f"כתוב תמצית ותובנה חכמה אחת בעברית (2-3 משפטים בלבד) המסכמת את מצב השוק, טווח המחירים או טיפ קנייה/חיפוש שימושי לישראלים. "
        f"טקסט ישיר בעברית בלבד, ללא הקדמות וללא מרכאות."
    )

    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 512}
    }

    models = ["gemini-2.5-flash", "gemini-2.5-flash-lite"]
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": GEMINI_API_KEY
            },
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=12) as response:
                payload = json.loads(response.read().decode("utf-8"))
                candidates = payload.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts:
                        text = parts[0].get("text", "").strip()
                        if text:
                            print(f"[AI ENGINE] Gemini ({model}) generated market summary.")
                            return text
        except Exception as e:
            print(f"[AI ENGINE WARN] Gemini ({model}) error: {e}")
            continue

    return None


# --- Tier 2: Groq Free Tier ---
def call_groq_summary(query: str, category: str, results: List[Dict[str, Any]]) -> Optional[str]:
    """Generates Hebrew market insights via Groq Free Tier."""
    if not GROQ_API_KEY:
        return None

    simplified_results = [
        {"title": r.get("title"), "price": r.get("price"), "location": r.get("location"), "source": r.get("source")}
        for r in results[:6]
    ]

    prompt = (
        f"אתה עוזר החיפוש החכם של 'ישראלi'. המשתמש חיפש: '{query}'. "
        f"תוצאות מהרשת: {json.dumps(simplified_results, ensure_ascii=False)}. "
        f"ספק תובנה קצרה ותמציתית בעברית (2-3 משפטים) על טווח המחירים, ההיצע וטיפ מועיל. טקסט ישיר בלבד."
    )

    models = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
    for model in models:
        body = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
            "max_tokens": 200
        }
        req = urllib.request.Request(
            "https://api.groq.com/openai/v1/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "User-Agent": "IsraeliBot/2.0"
            },
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                payload = json.loads(response.read().decode("utf-8"))
                choices = payload.get("choices") or []
                text = choices[0].get("message", {}).get("content", "").strip() if choices else ""
                if text:
                    print(f"[AI ENGINE] Groq ({model}) generated market summary.")
                    return text
        except Exception as e:
            print(f"[AI ENGINE WARN] Groq ({model}) error: {e}")
            continue

    return None


# --- Unified AI Synthesizer ---
def get_ai_market_summary(query: str, category: str, results: List[Dict[str, Any]]) -> str:
    """
    Multi-tier synthesizer that produces an insightful Hebrew market summary.
    Gemini Free Tier -> Groq Free Tier -> Local Rule-based NLP Engine (zero key required).
    """
    # 1. Try Gemini Free Tier
    if GEMINI_API_KEY:
        res = call_gemini_summary(query, category, results)
        if res:
            return res

    # 2. Try Groq Free Tier
    if GROQ_API_KEY:
        res = call_groq_summary(query, category, results)
        if res:
            return res

    # 3. Fall back to built-in zero-key local NLP engine (100% reliability, zero external keys)
    return generate_local_market_summary(query, category, results)
