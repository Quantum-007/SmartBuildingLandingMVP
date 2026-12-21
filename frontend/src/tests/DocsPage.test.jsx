import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import DocsPage from '../pages/DocsPage'
import App from '../App'
import { searchDocs } from '../lib/docsCatalog'
import { executeExplorerRequest, API_EXPLORER_ENDPOINTS } from '../lib/apiExplorer'

describe('docs catalog search', () => {
  it('finds package articles by keyword', () => {
    const hits = searchDocs('HiGHS')
    expect(hits.some((article) => article.id === 'mpc-optimizer')).toBe(true)
    expect(searchDocs('TimescaleDB').some((article) => article.section === 'compose')).toBe(true)
    expect(searchDocs('no-such-topic-xyz')).toHaveLength(0)
  })
})

describe('DocsPage', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.reject(new Error('offline'))))
  })

  it('renders searchable docs for all four engineering packages', () => {
    render(
      <MemoryRouter>
        <DocsPage />
      </MemoryRouter>
    )

    expect(screen.getByTestId('docs-page')).toBeInTheDocument()
    expect(screen.getByTestId('doc-mpc-optimizer')).toBeInTheDocument()
    expect(screen.getByTestId('doc-feeder-twin')).toBeInTheDocument()
    expect(screen.getByTestId('doc-protocol-gateway')).toBeInTheDocument()
    expect(screen.getByTestId('doc-telemetry-stream')).toBeInTheDocument()
    expect(screen.getByTestId('doc-flask-backend')).toBeInTheDocument()
    expect(screen.getByTestId('doc-docker-compose')).toBeInTheDocument()
    expect(screen.getByTestId('api-explorer')).toBeInTheDocument()
  })

  it('filters articles from the search box', () => {
    render(
      <MemoryRouter>
        <DocsPage />
      </MemoryRouter>
    )

    fireEvent.change(screen.getByTestId('docs-search'), { target: { value: 'OpenADR' } })
    expect(screen.getByTestId('doc-protocol-gateway')).toBeInTheDocument()
    expect(screen.queryByTestId('doc-telemetry-stream')).not.toBeInTheDocument()
  })

  it('executes explorer requests and shows formatted fallback JSON when offline', async () => {
    render(
      <MemoryRouter>
        <DocsPage />
      </MemoryRouter>
    )

    fireEvent.click(screen.getByTestId('try-mpc-benchmark'))
    expect(await screen.findByTestId('result-mpc-benchmark')).toHaveTextContent('Live API unavailable')
    expect(screen.getByTestId('result-mpc-benchmark')).toHaveTextContent('summer_heatwave')

    fireEvent.click(screen.getByTestId('try-platform-step'))
    expect(await screen.findByTestId('result-platform-step')).toHaveTextContent('offline-fallback')
  })
})

describe('API explorer client', () => {
  it('returns live JSON when fetch succeeds', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({
      ok: true,
      status: 200,
      text: async () => JSON.stringify({ report: { cost_savings_pct: 89.05 } }),
    })))

    const result = await executeExplorerRequest(API_EXPLORER_ENDPOINTS[0])
    expect(result.source).toBe('live')
    expect(result.status).toBe(200)
    expect(result.body.report.cost_savings_pct).toBe(89.05)
  })
})

describe('Docs route', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.reject(new Error('offline'))))
  })

  it('wires /docs into the React router', async () => {
    window.history.pushState({}, 'Docs', '/docs')
    render(<App />)
    expect(await screen.findByTestId('docs-page')).toBeInTheDocument()
    await waitFor(() => {
      expect(screen.getByRole('link', { name: 'Docs' })).toBeInTheDocument()
    })
  })
})
