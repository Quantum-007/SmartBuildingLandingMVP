import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import ProductPage from '../pages/ProductPage'
import App from '../App'

function renderWithRouter(ui) {
  return render(<MemoryRouter>{ui}</MemoryRouter>)
}

describe('ProductPage', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.reject(new Error('offline'))))
  })

  it('renders the flagship value proposition, architecture, and verified benchmarks', async () => {
    renderWithRouter(<ProductPage />)

    expect(screen.getByTestId('product-page')).toBeInTheDocument()
    expect(screen.getByText('Quantum Smart Building')).toBeInTheDocument()
    expect(screen.getByText('Maryland Neighborhood Power')).toBeInTheDocument()
    expect(screen.getByTestId('architecture-diagram')).toBeInTheDocument()
    expect(screen.getByTestId('benchmark-cost-savings')).toHaveTextContent('89.05%')
    expect(screen.getByTestId('benchmark-island-survival')).toHaveTextContent('24 h vs 2.25 h')
    expect(screen.getByTestId('benchmark-solve-time')).toHaveTextContent('22.9 ms')
    expect(screen.getByTestId('benchmark-voltage')).toHaveTextContent('0.973–1.000 pu')
    expect(screen.getByTestId('benchmark-saidi')).toHaveTextContent('SAIDI −62.2%')
    expect(screen.getByTestId('roi-calculator')).toBeInTheDocument()
    expect(await screen.findByTestId('roi-source')).toHaveTextContent('Deterministic math fallback')
  })

  it('updates live ROI outputs when solar capacity changes', async () => {
    renderWithRouter(<ProductPage />)
    const savings = await screen.findByTestId('roi-annual-savings')
    const before = savings.textContent

    fireEvent.change(screen.getByTestId('roi-solar'), { target: { value: '900' } })

    await waitFor(() => {
      expect(screen.getByTestId('roi-annual-savings').textContent).not.toEqual(before)
    })
    expect(screen.getByTestId('roi-utility')).toHaveValue('pepco')
  })

  it('recomputes savings after switching Maryland utilities', async () => {
    renderWithRouter(<ProductPage />)
    await screen.findByTestId('roi-annual-savings')
    const pepco = screen.getByTestId('roi-annual-savings').textContent

    fireEvent.change(screen.getByTestId('roi-utility'), { target: { value: 'smeco' } })

    await waitFor(() => {
      expect(screen.getByTestId('roi-annual-savings').textContent).not.toEqual(pepco)
    })
  })
})

describe('Product and docs routes', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.reject(new Error('offline'))))
  })

  it('wires /product into the React router', async () => {
    window.history.pushState({}, 'Product', '/product')
    render(<App />)
    expect(await screen.findByTestId('product-page')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Product' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Docs' })).toBeInTheDocument()
  })
})
