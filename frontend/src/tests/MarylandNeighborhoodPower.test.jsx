import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import MarylandNeighborhoodPower from '../components/MarylandNeighborhoodPower'
import EnergyManagement from '../pages/EnergyManagement'
import LandingPage from '../pages/LandingPage'

vi.mock('recharts', () => ({
  ResponsiveContainer: ({ children }) => <div data-testid="chart-container">{children}</div>,
  AreaChart: ({ children }) => <div data-testid="area-chart">{children}</div>,
  BarChart: ({ children }) => <div data-testid="bar-chart">{children}</div>,
  Area: () => <div data-testid="area" />,
  Bar: () => <div data-testid="bar" />,
  ReferenceLine: () => <div data-testid="reference-line" />,
  XAxis: () => <div data-testid="x-axis" />,
  YAxis: () => <div data-testid="y-axis" />,
  CartesianGrid: () => <div data-testid="grid" />,
  Tooltip: () => <div data-testid="tooltip" />,
}))

function renderWithRouter(ui) {
  return render(<MemoryRouter>{ui}</MemoryRouter>)
}

describe('MarylandNeighborhoodPower', () => {
  it('renders campus, battery, neighborhood, and savings metrics', () => {
    renderWithRouter(<MarylandNeighborhoodPower />)

    expect(screen.getByText('Maryland Neighborhood Power / Microgrid')).toBeInTheDocument()
    expect(screen.getByText(/Bethesda, Montgomery County, Maryland/)).toBeInTheDocument()
    expect(screen.getByTestId('metric-generation')).toBeInTheDocument()
    expect(screen.getByTestId('metric-battery')).toBeInTheDocument()
    expect(screen.getByTestId('metric-export')).toBeInTheDocument()
    expect(screen.getByTestId('metric-savings')).toBeInTheDocument()
    expect(screen.getByTestId('neighborhood-homes').children.length).toBe(36)
  })

  it('updates neighborhood export when priority changes', () => {
    renderWithRouter(<MarylandNeighborhoodPower />)

    const slider = screen.getByTestId('export-priority')
    const exportCard = screen.getByTestId('metric-export')
    const before = exportCard.textContent

    fireEvent.change(screen.getByTestId('sim-hour'), { target: { value: '13' } })
    fireEvent.change(slider, { target: { value: '5' } })
    const low = exportCard.textContent
    fireEvent.change(slider, { target: { value: '100' } })
    const high = exportCard.textContent

    expect(low).not.toEqual(high)
    expect(before).toBeTruthy()
  })

  it('simulates a Maryland peak demand event', () => {
    renderWithRouter(<MarylandNeighborhoodPower />)

    fireEvent.click(screen.getByTestId('simulate-peak'))

    expect(screen.getByTestId('grid-status')).toHaveTextContent('Pepco peak demand')
    expect(screen.getByText(/Maryland peak pricing is active/)).toBeInTheDocument()
  })

  it('simulates a Pepco outage and can restore grid service', () => {
    renderWithRouter(<MarylandNeighborhoodPower />)

    fireEvent.click(screen.getByTestId('simulate-outage'))
    expect(screen.getByTestId('grid-status')).toHaveTextContent('Islanded · Pepco outage')
    expect(screen.getByText(/Campus is islanded/)).toBeInTheDocument()

    fireEvent.click(screen.getByTestId('restore-grid'))
    expect(screen.getByTestId('grid-status')).toHaveTextContent('Grid-tied · Pepco')
  })
})

describe('EnergyManagement', () => {
  it('shows campus energy metrics and the embedded Maryland microgrid', () => {
    renderWithRouter(<EnergyManagement />)

    expect(screen.getByTestId('energy-management')).toBeInTheDocument()
    expect(screen.getByText('Energy Management')).toBeInTheDocument()
    expect(screen.getByText('Solar Production')).toBeInTheDocument()
    expect(screen.getAllByText('Neighborhood Export').length).toBeGreaterThan(0)
    expect(screen.getByTestId('maryland-microgrid')).toBeInTheDocument()
    expect(screen.getByTestId('microgrid-controls')).toBeInTheDocument()
  })
})

describe('LandingPage', () => {
  it('links to the Maryland neighborhood power experience', () => {
    renderWithRouter(<LandingPage />)

    expect(screen.getAllByText('Maryland Neighborhood Power').length).toBeGreaterThan(0)
    expect(screen.getByText('Powering a Maryland Neighborhood')).toBeInTheDocument()
    expect(screen.getAllByRole('link', { name: /Maryland Microgrid|neighborhood power/i }).length).toBeGreaterThan(0)
    expect(screen.getByRole('link', { name: 'Product' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Docs' })).toBeInTheDocument()
  })
})
