# תמצא לי (ישראלi) — Israeli Marketplace AI Search Engine

**תמצא לי** הוא מנוע חיפוש חכם ללוחות ישראליים בזמן אמת (יד2, מדלן, דרושים, AllJobs, זאפ ועוד), עם מנתח כוונות NLP בעברית ותובנות שוק חיות מבוססות AI.

**Live Demo:** https://isr-aeli.vercel.app/

## Features
- **Hebrew Intent Parser (Zero-Key):** זיהוי אוטומטי של קטגוריה (נדל״ן, רכבים, דרושים, יד שנייה), מספר חדרים, שנתון ותקציב (כולל המרת "אלף").
- **Live Israeli Marketplace Scraping:** שליפת מודעות אמיתיות עם מחירים, מיקומים וקישורים ישירים מלוחות מובילים בישראל.
- **Multi-Tier AI Market Summary:** סיכום שוק קצר בעברית באמצעות Google Gemini / Groq עם מנוע מקומי אוף-ליין כגיבוי.
- **Fast Modern UI:** ממשק React 19 + Vite + Tailwind CSS v4 מותאם ל-RTL.

## Tech Stack
- **Backend:** Python, FastAPI, Uvicorn, DuckDuckGo Search (`ddgs`), Gemini / Groq APIs
- **Frontend:** React 19, Vite, Tailwind CSS v4
- **Deployment:** Render (Backend) + Vercel (Frontend)

## Quick Start

### Backend
```bash
pip install -r requirements.txt
uvicorn backend.main:app --reload --port 8000
```

### Frontend
```bash
cd israeli-frontend
npm install
npm run dev
```
