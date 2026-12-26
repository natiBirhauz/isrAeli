import React, { useState } from 'react';
import logo from './assets/logo.png';

// Dynamically select API base URL: explicit env var first, else localhost for dev, else Render
const getApiBase = () => {
  if (import.meta.env.VITE_API_BASE_URL) {
    return import.meta.env.VITE_API_BASE_URL.replace(/\/$/, "");
  }
  if (typeof window !== 'undefined') {
    const host = window.location.hostname;
    if (host === 'localhost' || host === '127.0.0.1') {
      return 'http://localhost:8000';
    }
  }
  return 'https://israeli.onrender.com';
};

const isSafeUrl = (url) => typeof url === 'string' && /^https?:\/\//i.test(url);

const API_BASE = getApiBase();

export default function App() {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [aiSummary, setAiSummary] = useState('');
  const [loading, setLoading] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);
  const [error, setError] = useState(null);

  const handleSearch = async () => {
    const q = query.trim();
    if (!q) return;

    setLoading(true);
    setHasSearched(true);
    setError(null);

    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 25000);

    try {
      const url = `${API_BASE}/search?q=${encodeURIComponent(q)}`;
      const res = await fetch(url, { signal: controller.signal });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({ detail: 'שגיאה בביצוע החיפוש' }));
        throw new Error(typeof errData.detail === 'string' ? errData.detail : JSON.stringify(errData.detail));
      }
      const data = await res.json();
      setResults(data.results || []);
      setAiSummary(data.ai_summary || '');
    } catch (err) {
      console.error(err);
      setError(
        err.name === 'AbortError'
          ? 'החיפוש לקח יותר מדי זמן. נסה שוב בעוד רגע.'
          : err.message || 'לא הצלחנו לבצע את החיפוש. נסה שוב בעוד רגע.'
      );
      setResults([]);
      setAiSummary('');
    } finally {
      clearTimeout(timeoutId);
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#149fa8] flex flex-col items-center p-4 sm:p-6 font-sans">
      <main className="w-full max-w-xl flex flex-col items-center mt-6">
        {/* Logo */}
        <img src={logo} alt="ישראלi לוגו" className="h-32 w-auto mb-8 drop-shadow" />

        {/* Search Bar */}
        <div className="flex w-full mb-6 shadow-lg rounded-xl overflow-hidden bg-white">
          <input
            type="text"
            className="flex-grow p-4 text-gray-800 placeholder-gray-400 focus:outline-none text-lg text-right"
            placeholder="מה אתה מחפש? דירה 3 חדרים, טויוטה קורולה..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
            disabled={loading}
            dir="rtl"
          />
          <button
            className="bg-blue-500 text-white font-bold px-6 hover:bg-blue-600 transition-colors disabled:bg-blue-300 disabled:cursor-not-allowed text-lg"
            onClick={handleSearch}
            disabled={loading || !query.trim()}
          >
            {loading ? 'מחפש...' : 'חפש'}
          </button>
        </div>

        {/* Error message */}
        {error && (
          <p className="bg-red-100 text-red-700 p-3 rounded-lg text-center mb-4 w-full text-sm font-medium">
            {error}
          </p>
        )}

        {/* AI Insight (clean and simple) */}
        {aiSummary && !loading && (
          <div className="w-full bg-white/95 rounded-lg p-4 mb-4 text-right shadow text-gray-800 text-sm">
            <p className="font-bold text-blue-600 mb-1">💡 תובנות AI:</p>
            <p className="leading-relaxed">{aiSummary}</p>
          </div>
        )}

        {/* Results List */}
        <div className="w-full grid grid-cols-1 gap-4">
          {results.map((item, idx) => (
            <div key={item.url || idx} className="bg-white p-5 rounded-lg shadow-md border border-gray-200 text-right">
              <div className="flex justify-between items-center mb-1">
                <span className="text-xs font-semibold px-2 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-100">
                  {item.source || 'אתר אינטרנט'}
                </span>
                <span className="text-sm font-bold text-emerald-600">
                  {item.price}
                </span>
              </div>
              <h2 className="text-lg font-semibold text-gray-900 mt-1">{item.title}</h2>
              <p className="text-gray-700 my-2 text-sm leading-relaxed">{item.description}</p>
              <div className="flex justify-between items-center mt-3 pt-2 border-t border-gray-100">
                <span className="text-xs text-gray-500">
                  {item.location && item.location !== 'כל הארץ' ? `📍 ${item.location}` : ''}
                </span>
                {isSafeUrl(item.url) && (
                  <a
                    href={item.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-blue-500 hover:underline font-semibold text-sm"
                  >
                    לצפייה במודעה ↗
                  </a>
                )}
              </div>
            </div>
          ))}
        </div>

        {/* No results */}
        {!loading && hasSearched && results.length === 0 && !error && (
          <div className="text-center mt-4 text-white">
            <p className="text-lg font-medium">לא נמצאו תוצאות. נסה לחפש במילים אחרות.</p>
          </div>
        )}
      </main>
    </div>
  );
}
