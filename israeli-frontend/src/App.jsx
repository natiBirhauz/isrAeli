import React, { useState, useEffect, useMemo } from 'react';
import logo from './assets/logo.png';

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");

// Category definitions
const CATEGORIES = [
  { id: 'all', label: '🌟 הכל', hint: 'חיפוש בכל הלוחות בישראל' },
  { id: 'apartment', label: '🏠 דירות ונדל״ן', hint: 'יד2, מדלן, הומלס' },
  { id: 'car', label: '🚗 רכבים', hint: 'יד2 רכב, Carwiz, לוח פוקוס' },
  { id: 'job', label: '💼 דרושים ומשרות', hint: 'AllJobs, דרושים IL' },
  { id: 'secondhand', label: '📱 מוצרים ויד שנייה', hint: 'יד2, זאפ, מכשירי סלולר' },
];

const DEFAULT_SUGGESTIONS = [
  { text: 'דירת 3 חדרים להשכרה בתל אביב', cat: 'apartment', icon: '🏠' },
  { text: 'טויוטה קורולה יד שניה', cat: 'car', icon: '🚗' },
  { text: 'מפתח פייתון ג\'וניור היברידי', cat: 'job', icon: '💼' },
  { text: 'אייפון 15 פרו יד שניה', cat: 'secondhand', icon: '📱' },
  { text: 'דירת 4 חדרים למכירה בחיפה', cat: 'apartment', icon: '🏢' },
  { text: 'סלון פינתי במצב חדש', cat: 'secondhand', icon: '🛋️' },
];

// Helper to get source badge style
function getSourceBadge(source, badgeColor) {
  const map = {
    orange: 'bg-amber-500/20 text-amber-300 border-amber-500/40',
    purple: 'bg-purple-500/20 text-purple-300 border-purple-500/40',
    blue: 'bg-blue-500/20 text-blue-300 border-blue-500/40',
    sky: 'bg-sky-500/20 text-sky-300 border-sky-500/40',
    teal: 'bg-teal-500/20 text-teal-300 border-teal-500/40',
    red: 'bg-rose-500/20 text-rose-300 border-rose-500/40',
    yellow: 'bg-yellow-500/20 text-yellow-300 border-yellow-500/40',
    indigo: 'bg-indigo-500/20 text-indigo-300 border-indigo-500/40',
    gray: 'bg-slate-700/40 text-slate-300 border-slate-600/40',
  };
  return map[badgeColor] || map.gray;
}

export default function App() {
  const [query, setQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [results, setResults] = useState([]);
  const [aiSummary, setAiSummary] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [hasSearched, setHasSearched] = useState(false);
  const [loadingStep, setLoadingStep] = useState(0);

  // Filters & Sorting
  const [sourceFilter, setSourceFilter] = useState('all');
  const [sortBy, setSortBy] = useState('relevance'); // relevance | price_asc | price_desc
  const [toastMessage, setToastMessage] = useState('');

  // Rotate loading step messages
  useEffect(() => {
    let timer;
    if (loading) {
      setLoadingStep(0);
      timer = setInterval(() => {
        setLoadingStep((prev) => (prev + 1) % 3);
      }, 1600);
    }
    return () => clearInterval(timer);
  }, [loading]);

  const showToast = (msg) => {
    setToastMessage(msg);
    setTimeout(() => setToastMessage(''), 2500);
  };

  const handleSearch = async (overrideQuery = null, overrideCat = null) => {
    const q = (overrideQuery !== null ? overrideQuery : query).trim();
    if (!q) return;

    const cat = overrideCat !== null ? overrideCat : selectedCategory;

    setLoading(true);
    setError(null);
    setHasSearched(true);
    setSourceFilter('all');

    try {
      const url = `${API_BASE}/search?q=${encodeURIComponent(q)}&category=${encodeURIComponent(cat)}`;
      const res = await fetch(url);
      if (!res.ok) {
        const errData = await res.json().catch(() => ({ detail: 'שגיאה בסריקה' }));
        throw new Error(errData.detail || 'לא ניתן לטעון תוצאות כרגע.');
      }
      const data = await res.json();
      setResults(data.results || []);
      setAiSummary(data.ai_summary || '');
      if (data.category && data.category !== 'general' && cat === 'all') {
        setSelectedCategory(data.category);
      }
    } catch (err) {
      console.error('Search error:', err);
      setError(err.message || 'אירעה שגיאה בביצוע החיפוש. אנא נסה שוב.');
      setResults([]);
      setAiSummary('');
    } finally {
      setLoading(false);
    }
  };

  const handleSuggestionClick = (item) => {
    setQuery(item.text);
    setSelectedCategory(item.cat || 'all');
    handleSearch(item.text, item.cat || 'all');
  };

  const handleCopyLink = (url) => {
    if (navigator.clipboard) {
      navigator.clipboard.writeText(url);
      showToast('הקישור הועתק ללוח בהצלחה! 📋');
    }
  };

  const handleShare = (item) => {
    if (navigator.share) {
      navigator.share({
        title: item.title,
        text: `${item.title} - ${item.price}`,
        url: item.url,
      }).catch(() => {});
    } else {
      handleCopyLink(item.url);
    }
  };

  // Available sources from current results
  const availableSources = useMemo(() => {
    const s = new Set();
    results.forEach((r) => r.source && s.add(r.source));
    return Array.from(s);
  }, [results]);

  // Filter & Sort Results
  const filteredResults = useMemo(() => {
    let list = [...results];

    // Source filter
    if (sourceFilter !== 'all') {
      list = list.filter((r) => r.source === sourceFilter);
    }

    // Numeric price helper
    const parseNumPrice = (priceStr) => {
      if (!priceStr) return null;
      const num = priceStr.replace(/[^\d]/g, '');
      return num ? parseInt(num, 10) : null;
    };

    // Sorting
    if (sortBy === 'price_asc') {
      list.sort((a, b) => {
        const pa = parseNumPrice(a.price);
        const pb = parseNumPrice(b.price);
        if (pa === null && pb === null) return 0;
        if (pa === null) return 1;
        if (pb === null) return -1;
        return pa - pb;
      });
    } else if (sortBy === 'price_desc') {
      list.sort((a, b) => {
        const pa = parseNumPrice(a.price);
        const pb = parseNumPrice(b.price);
        if (pa === null && pb === null) return 0;
        if (pa === null) return 1;
        if (pb === null) return -1;
        return pb - pa;
      });
    }

    return list;
  }, [results, sourceFilter, sortBy]);

  const loadingMessages = [
    '🔍 סורק לוחות אינטרנט בישראל (יד2, מדלן, דרושים)...',
    '⚡ מחלץ מודעות, מחירים וקישורים מאומתים בזמן אמת...',
    '🤖 מנתח תובנות שוק ומחירים באמצעות בינה מלאכותית...'
  ];

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans selection:bg-cyan-500 selection:text-black">
      {/* Toast Notification */}
      {toastMessage && (
        <div className="fixed bottom-6 left-1/2 -translate-x-1/2 z-50 bg-cyan-500 text-slate-950 font-bold px-6 py-3 rounded-full shadow-2xl transition-all animate-bounce flex items-center gap-2">
          <span>{toastMessage}</span>
        </div>
      )}

      {/* Top Banner Navigation */}
      <header className="w-full border-b border-slate-800/80 bg-slate-900/60 backdrop-blur-md sticky top-0 z-40">
        <div className="max-w-6xl mx-auto px-4 py-3 flex items-center justify-between flex-wrap gap-3">
          <div className="flex items-center gap-3 cursor-pointer" onClick={() => { setQuery(''); setHasSearched(false); setResults([]); }}>
            <img src={logo} alt="ישראלi" className="h-10 w-auto drop-shadow-md rounded" />
            <div>
              <div className="flex items-center gap-2">
                <span className="font-extrabold text-2xl tracking-tight bg-gradient-to-r from-cyan-400 via-sky-300 to-indigo-400 bg-clip-text text-transparent">
                  ישראלi
                </span>
                <span className="text-[10px] uppercase font-bold tracking-widest px-2 py-0.5 rounded-full bg-cyan-500/10 text-cyan-300 border border-cyan-500/30">
                  AI Real Search
                </span>
              </div>
              <p className="text-xs text-slate-400 hidden sm:block">סורק לוחות בזמן אמת</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-emerald-500/10 text-emerald-300 border border-emerald-500/30">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
              סריקה חיה פתוחה לכולם
            </span>
            <span className="hidden md:inline-flex px-2.5 py-1 rounded-full text-xs font-medium bg-slate-800 text-slate-300 border border-slate-700">
              100% חינם ללא הרשמה
            </span>
          </div>
        </div>
      </header>

      {/* Hero & Search Area */}
      <main className="flex-1 max-w-6xl w-full mx-auto px-4 py-8 flex flex-col items-center">
        {/* Main Title */}
        <div className="text-center max-w-2xl mb-8 mt-2">
          <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight mb-3">
            חפש כל דבר ברשת הישראלית
          </h1>
          <p className="text-slate-400 text-sm sm:text-base leading-relaxed">
            מנוע חיפוש חכם שסורק בזמן אמת את <span className="text-cyan-300 font-semibold">יד2</span>,{' '}
            <span className="text-purple-300 font-semibold">מדלן</span>,{' '}
            <span className="text-sky-300 font-semibold">AllJobs</span>,{' '}
            <span className="text-teal-300 font-semibold">דרושים IL</span> ולוחות מובילים — עם תובנות AI חופשיות.
          </p>
        </div>

        {/* Category Filter Pills */}
        <div className="w-full max-w-3xl flex items-center justify-start sm:justify-center gap-2 overflow-x-auto pb-3 mb-4 scrollbar-none">
          {CATEGORIES.map((cat) => (
            <button
              key={cat.id}
              onClick={() => {
                setSelectedCategory(cat.id);
                if (query.trim()) handleSearch(query, cat.id);
              }}
              className={`px-4 py-2 rounded-xl text-sm font-semibold whitespace-nowrap transition-all duration-200 border ${
                selectedCategory === cat.id
                  ? 'bg-cyan-500 text-slate-950 border-cyan-400 shadow-lg shadow-cyan-500/25 scale-105'
                  : 'bg-slate-900/80 text-slate-300 border-slate-800 hover:border-slate-700 hover:bg-slate-800'
              }`}
            >
              {cat.label}
            </button>
          ))}
        </div>

        {/* Search Input Box */}
        <div className="w-full max-w-3xl mb-4">
          <div className="relative flex items-center rounded-2xl bg-slate-900/90 border border-slate-700/70 shadow-2xl focus-within:border-cyan-400 focus-within:ring-2 focus-within:ring-cyan-500/30 transition-all p-1.5">
            <div className="pr-3 text-slate-400">
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
            </div>

            <input
              type="text"
              className="flex-1 bg-transparent text-slate-100 placeholder-slate-500 text-base sm:text-lg px-2 py-3 focus:outline-none"
              placeholder="מה תרצה לחפש? דירת 3 חדרים, טויוטה קורולה, מפתח פייתון, אייפון 15..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
              dir="rtl"
            />

            {query && (
              <button
                onClick={() => setQuery('')}
                className="p-2 text-slate-400 hover:text-slate-200 text-sm font-bold ml-1"
                title="נקה"
              >
                ✕
              </button>
            )}

            <button
              onClick={() => handleSearch()}
              disabled={loading || !query.trim()}
              className="bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-bold px-6 py-3 rounded-xl transition-all shadow-md hover:shadow-cyan-500/20 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2 whitespace-nowrap"
            >
              {loading ? (
                <>
                  <svg className="animate-spin h-5 w-5 text-slate-950" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"></path>
                  </svg>
                  <span>סורק...</span>
                </>
              ) : (
                <span>חפש ברשת</span>
              )}
            </button>
          </div>
        </div>

        {/* Quick Suggestion Chips */}
        {!hasSearched && (
          <div className="w-full max-w-3xl flex flex-col items-center mt-2 mb-8">
            <span className="text-xs text-slate-400 mb-2 font-medium">חיפושים פופולריים לדוגמה:</span>
            <div className="flex flex-wrap justify-center gap-2">
              {DEFAULT_SUGGESTIONS.map((item, idx) => (
                <button
                  key={idx}
                  onClick={() => handleSuggestionClick(item)}
                  className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-xs text-slate-300 hover:text-cyan-300 hover:border-cyan-500/40 hover:bg-slate-850 transition-all flex items-center gap-1.5"
                >
                  <span>{item.icon}</span>
                  <span>{item.text}</span>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Loading State Banner */}
        {loading && (
          <div className="w-full max-w-3xl my-8 p-8 glass-panel rounded-2xl text-center flex flex-col items-center justify-center animate-scan">
            <div className="w-16 h-16 mb-4 rounded-2xl bg-cyan-500/10 border border-cyan-500/30 flex items-center justify-center">
              <svg className="animate-spin h-8 w-8 text-cyan-400" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-20" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                <path className="opacity-80" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"></path>
              </svg>
            </div>
            <p className="text-lg font-bold text-slate-200 mb-2">
              {loadingMessages[loadingStep]}
            </p>
            <p className="text-xs text-slate-400">
              אנחנו סורקים עשרות תוצאות מקוריות ברשת כדי לוודא מחירים וקישורים תקינים
            </p>
          </div>
        )}

        {/* Error State */}
        {error && !loading && (
          <div className="w-full max-w-3xl my-6 p-5 rounded-xl bg-red-950/40 border border-red-800/60 text-red-200 text-center">
            <p className="font-bold mb-1">שגיאה בחיפוש</p>
            <p className="text-sm text-red-300">{error}</p>
            <button
              onClick={() => handleSearch()}
              className="mt-3 px-4 py-1.5 bg-red-800/40 hover:bg-red-800/60 text-xs font-bold rounded-lg border border-red-700/50 transition-all"
            >
              נסה שוב
            </button>
          </div>
        )}

        {/* AI Insight Card */}
        {aiSummary && !loading && (
          <div className="w-full max-w-3xl mb-6 p-5 rounded-2xl bg-gradient-to-r from-slate-900 via-slate-900/95 to-slate-900 border border-cyan-500/30 shadow-xl relative overflow-hidden">
            <div className="absolute top-0 right-0 h-1 w-full bg-gradient-to-r from-cyan-400 via-sky-400 to-indigo-500"></div>
            <div className="flex items-start gap-3.5">
              <div className="p-2.5 rounded-xl bg-cyan-500/10 border border-cyan-500/30 text-cyan-300 shrink-0">
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
              </div>
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <h3 className="font-bold text-base text-cyan-300">תובנות AI של ישראלi</h3>
                  <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-200 font-semibold">
                    ניתוח שוק חי
                  </span>
                </div>
                <p className="text-slate-300 text-sm leading-relaxed">
                  {aiSummary}
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Search Results Controls (Filter by Source, Sorting) */}
        {hasSearched && !loading && results.length > 0 && (
          <div className="w-full max-w-3xl flex flex-wrap items-center justify-between gap-3 mb-6 pb-3 border-b border-slate-800/60">
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold text-slate-400">
                נמצאו {results.length} מודעות אמיתיות:
              </span>
              {availableSources.length > 1 && (
                <div className="flex items-center gap-1.5 flex-wrap">
                  <button
                    onClick={() => setSourceFilter('all')}
                    className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition-all ${
                      sourceFilter === 'all'
                        ? 'bg-slate-700 text-white'
                        : 'bg-slate-900 text-slate-400 hover:text-slate-200'
                    }`}
                  >
                    הכל
                  </button>
                  {availableSources.map((src) => (
                    <button
                      key={src}
                      onClick={() => setSourceFilter(src)}
                      className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition-all ${
                        sourceFilter === src
                          ? 'bg-cyan-500 text-slate-950 font-bold'
                          : 'bg-slate-900 text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      {src}
                    </button>
                  ))}
                </div>
              )}
            </div>

            <div className="flex items-center gap-2">
              <span className="text-xs text-slate-400">מיון:</span>
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                className="bg-slate-900 border border-slate-800 text-slate-200 text-xs rounded-lg px-2.5 py-1 focus:outline-none focus:border-cyan-500"
              >
                <option value="relevance">הכי רלוונטי</option>
                <option value="price_asc">מחיר: מהנמוך לגבוה</option>
                <option value="price_desc">מחיר: מהגבוה לנמוך</option>
              </select>
            </div>
          </div>
        )}

        {/* Results List */}
        {!loading && hasSearched && filteredResults.length > 0 && (
          <div className="w-full max-w-3xl grid grid-cols-1 gap-4">
            {filteredResults.map((item, idx) => (
              <div
                key={idx}
                className="glass-panel glass-panel-hover rounded-2xl p-5 transition-all duration-200 flex flex-col justify-between text-right group"
              >
                <div>
                  {/* Top Bar: Source Badge + Location + Price */}
                  <div className="flex items-center justify-between gap-3 mb-2.5 flex-wrap">
                    <div className="flex items-center gap-2">
                      <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold border ${getSourceBadge(item.source, item.badge_color)}`}>
                        {item.source}
                      </span>
                      {item.location && item.location !== 'כל הארץ' && (
                        <span className="text-xs text-slate-400 flex items-center gap-1">
                          📍 {item.location}
                        </span>
                      )}
                      <span className="text-[11px] text-emerald-400 font-medium flex items-center gap-0.5">
                        <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 inline-block"></span>
                        אומת ברשת
                      </span>
                    </div>

                    <div className="text-left">
                      <span className="text-lg font-black text-emerald-400 tracking-tight bg-emerald-500/10 px-3 py-1 rounded-xl border border-emerald-500/20">
                        {item.price}
                      </span>
                    </div>
                  </div>

                  {/* Title */}
                  <h2 className="text-lg font-bold text-slate-100 mb-2 group-hover:text-cyan-300 transition-colors line-clamp-2">
                    {item.title}
                  </h2>

                  {/* Description Snippet */}
                  <p className="text-slate-300 text-sm mb-4 leading-relaxed line-clamp-3">
                    {item.description}
                  </p>
                </div>

                {/* Card Action Footer */}
                <div className="flex items-center justify-between pt-3 border-t border-slate-800/80 mt-1">
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleCopyLink(item.url)}
                      className="text-xs text-slate-400 hover:text-slate-200 px-2.5 py-1.5 rounded-lg bg-slate-850 hover:bg-slate-800 border border-slate-800 transition-all flex items-center gap-1"
                      title="העתק קישור"
                    >
                      <span>📋</span>
                      <span>העתק</span>
                    </button>
                    <button
                      onClick={() => handleShare(item)}
                      className="text-xs text-slate-400 hover:text-slate-200 px-2.5 py-1.5 rounded-lg bg-slate-850 hover:bg-slate-800 border border-slate-800 transition-all flex items-center gap-1"
                      title="שתף מודעה"
                    >
                      <span>🔗</span>
                      <span>שתף</span>
                    </button>
                  </div>

                  <a
                    href={item.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-bold bg-cyan-500/10 hover:bg-cyan-500 text-cyan-300 hover:text-slate-950 border border-cyan-500/30 transition-all duration-200 shadow-sm"
                  >
                    <span>לצפייה במודעה המקורית</span>
                    <span className="text-sm">↗</span>
                  </a>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Empty State */}
        {!loading && hasSearched && filteredResults.length === 0 && !error && (
          <div className="w-full max-w-xl my-12 p-8 glass-panel rounded-2xl text-center">
            <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-slate-800 flex items-center justify-center text-2xl">
              🔍
            </div>
            <h3 className="text-lg font-bold text-slate-200 mb-2">לא נמצאו מודעות פעילות</h3>
            <p className="text-slate-400 text-sm mb-4">
              לא מצאנו מודעות התואמות בדיוק את שאילתת החיפוש. נסה להשתמש במילים כלליות יותר או לבחור בקטגוריה אחרת.
            </p>
            <div className="flex flex-wrap justify-center gap-2">
              <button
                onClick={() => handleSearch('דירות להשכרה בתל אביב', 'apartment')}
                className="px-3 py-1.5 rounded-lg bg-slate-800 text-xs text-slate-300 hover:bg-slate-700"
              >
                דירות להשכרה בתל אביב
              </button>
              <button
                onClick={() => handleSearch('טויוטה קורולה למכירה', 'car')}
                className="px-3 py-1.5 rounded-lg bg-slate-800 text-xs text-slate-300 hover:bg-slate-700"
              >
                רכבי טויוטה קורולה
              </button>
            </div>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="w-full border-t border-slate-900 py-6 mt-12 bg-slate-950 text-center text-xs text-slate-500">
        <div className="max-w-6xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-3">
          <p>© {new Date().getFullYear()} ישראלi — מנוע חיפוש ישראלי חכם מבוסס AI חופשי</p>
          <div className="flex items-center gap-4 text-slate-400">
            <span>מקורות: יד2 • מדלן • AllJobs • דרושים IL • Carwiz</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
