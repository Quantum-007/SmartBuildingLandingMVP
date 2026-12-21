import { useMemo, useState } from 'react'
import { Search } from 'lucide-react'
import SiteHeader from '../components/SiteHeader'
import { DOC_ARTICLES, DOC_SECTIONS, searchDocs } from '../lib/docsCatalog'
import { API_EXPLORER_ENDPOINTS, executeExplorerRequest, formatJson } from '../lib/apiExplorer'

export default function DocsPage() {
  const [query, setQuery] = useState('')
  const [activeSection, setActiveSection] = useState('all')
  const [results, setResults] = useState({})
  const [runningId, setRunningId] = useState(null)

  const articles = useMemo(() => {
    const matched = searchDocs(query, DOC_ARTICLES)
    if (activeSection === 'all') return matched
    return matched.filter((article) => article.section === activeSection)
  }, [query, activeSection])

  async function runEndpoint(endpoint) {
    setRunningId(endpoint.id)
    const response = await executeExplorerRequest(endpoint)
    setResults((current) => ({ ...current, [endpoint.id]: response }))
    setRunningId(null)
  }

  return (
    <div className="min-h-screen bg-gray-50" data-testid="docs-page">
      <SiteHeader />
      <div className="max-w-7xl mx-auto px-6 py-10 grid lg:grid-cols-[240px_1fr] gap-8">
        <aside className="space-y-4">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Technical docs</h1>
            <p className="text-sm text-gray-600 mt-2">Search the four engineering packages, Flask API, and Compose stack.</p>
          </div>
          <label className="block">
            <span className="sr-only">Search documentation</span>
            <span className="relative block">
              <Search className="w-4 h-4 text-gray-400 absolute left-3 top-3" />
              <input
                data-testid="docs-search"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search docs"
                className="w-full rounded-lg border border-gray-300 bg-white pl-9 pr-3 py-2 text-sm"
              />
            </span>
          </label>
          <nav className="flex lg:flex-col gap-2 flex-wrap" aria-label="Documentation sections">
            <button
              type="button"
              className={`text-left text-sm px-3 py-2 rounded-lg ${activeSection === 'all' ? 'bg-gray-900 text-white' : 'bg-white border border-gray-200 text-gray-700'}`}
              onClick={() => setActiveSection('all')}
            >
              All sections
            </button>
            {DOC_SECTIONS.map((section) => (
              <button
                key={section.id}
                type="button"
                className={`text-left text-sm px-3 py-2 rounded-lg ${activeSection === section.id ? 'bg-gray-900 text-white' : 'bg-white border border-gray-200 text-gray-700'}`}
                onClick={() => setActiveSection(section.id)}
              >
                {section.label}
              </button>
            ))}
          </nav>
        </aside>

        <div className="space-y-8">
          <section className="space-y-4" data-testid="docs-articles">
            {articles.length === 0 && (
              <p className="text-gray-600 bg-white border border-gray-200 rounded-xl p-6">No articles match that search.</p>
            )}
            {articles.map((article) => (
              <article key={article.id} className="bg-white border border-gray-200 rounded-2xl p-6" data-testid={`doc-${article.id}`}>
                <p className="text-xs uppercase tracking-wide text-gray-500">{article.section}</p>
                <h2 className="text-xl font-semibold text-gray-900 mt-1">{article.title}</h2>
                <p className="text-gray-600 mt-2">{article.summary}</p>
                <div className="mt-4 space-y-3">
                  {article.body.map((paragraph) => (
                    <p key={paragraph} className="text-sm text-gray-700 leading-relaxed">
                      {paragraph}
                    </p>
                  ))}
                </div>
              </article>
            ))}
          </section>

          <section className="bg-white border border-gray-200 rounded-2xl p-6" data-testid="api-explorer">
            <h2 className="text-2xl font-bold text-gray-900">Live API Try-It Explorer</h2>
            <p className="text-gray-600 mt-2">
              Execute the open engineering endpoints and inspect formatted JSON. If the Flask API is down, the explorer shows a structured fallback payload.
            </p>
            <div className="mt-6 space-y-4">
              {API_EXPLORER_ENDPOINTS.map((endpoint) => {
                const result = results[endpoint.id]
                return (
                  <div key={endpoint.id} className="rounded-xl border border-gray-200 p-4" data-testid={`explorer-${endpoint.id}`}>
                    <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
                      <div>
                        <p className="text-sm font-mono text-gray-500">
                          {endpoint.method} {endpoint.path}
                        </p>
                        <h3 className="font-semibold text-gray-900">{endpoint.title}</h3>
                        <p className="text-sm text-gray-600 mt-1">{endpoint.description}</p>
                      </div>
                      <button
                        type="button"
                        data-testid={`try-${endpoint.id}`}
                        className="rounded-lg bg-gray-900 text-white px-4 py-2 text-sm disabled:opacity-60"
                        disabled={runningId === endpoint.id}
                        onClick={() => runEndpoint(endpoint)}
                      >
                        {runningId === endpoint.id ? 'Running…' : 'Try it'}
                      </button>
                    </div>
                    {result && (
                      <div className="mt-4" data-testid={`result-${endpoint.id}`}>
                        <p className="text-xs text-gray-500 mb-2">
                          {result.source === 'live' ? `HTTP ${result.status}` : 'Fallback'} · {result.latencyMs} ms
                        </p>
                        <pre className="text-xs bg-gray-950 text-gray-100 rounded-lg p-4 overflow-x-auto">
                          {formatJson(result.body)}
                        </pre>
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          </section>
        </div>
      </div>
    </div>
  )
}
