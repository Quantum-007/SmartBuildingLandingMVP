import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import MarylandNeighborhoodPower from '../components/MarylandNeighborhoodPower'
import GridEngineeringControlRoom from '../components/GridEngineeringControlRoom'

vi.mock('recharts', () => ({
  ResponsiveContainer: ({ children }) => <div data-testid="chart-container">{children}</div>,
  AreaChart: ({ children }) => <div data-testid="area-chart">{children}</div>,
  BarChart: ({ children }) => <div data-testid="bar-chart">{children}</div>,
  Area: () => <div data-testid="area" />,
  Bar: () => <div data-testid="bar" />,
  XAxis: () => <div data-testid="x-axis" />,
  YAxis: () => <div data-testid="y-axis" />,
  CartesianGrid: () => <div data-testid="grid" />,
  Tooltip: () => <div data-testid="tooltip" />,
  ReferenceLine: () => <div data-testid="reference-line" />,
}))

describe('GridEngineeringControlRoom', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.reject(new Error('offline'))))
  })

  it('renders fallback feeder, MPC, and gateway panels', async () => {
    render(<GridEngineeringControlRoom />)

    expect(await screen.findByTestId('grid-control-room')).toBeInTheDocument()
    expect(screen.getByText('Grid Engineering Control Room')).toBeInTheDocument()
    expect(screen.getByTestId('voltage-profile')).toBeInTheDocument()
    expect(screen.getByTestId('mpc-benchmark-card')).toBeInTheDocument()
    expect(screen.getByTestId('hil-health')).toBeInTheDocument()
    expect(screen.getByTestId('control-room-source')).toHaveTextContent('Deterministic fallback')
  })

  it('runs a closed-loop tick and OpenADR event from fallback controls', async () => {
    render(<GridEngineeringControlRoom />)
    await screen.findByTestId('run-closed-loop-tick')

    fireEvent.click(screen.getByTestId('run-closed-loop-tick'))
    expect(await screen.findByTestId('closed-loop-result')).toBeInTheDocument()

    fireEvent.click(screen.getByTestId('trigger-openadr'))
    expect(await screen.findByTestId('openadr-result')).toHaveTextContent('PEPCO-DR-1001')
  })
})

describe('MarylandNeighborhoodPower control room tab', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.reject(new Error('offline'))))
  })

  it('opens the grid engineering control room from the neighborhood view', async () => {
    render(
      <MemoryRouter>
        <MarylandNeighborhoodPower />
      </MemoryRouter>
    )

    fireEvent.click(screen.getByTestId('tab-control-room'))
    await waitFor(() => {
      expect(screen.getByTestId('grid-control-room')).toBeInTheDocument()
    })
    expect(screen.getByText('12.47 kV Feeder Voltage Profile')).toBeInTheDocument()
  })
})
