import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import SimpleWorkingOwnerDashboard from '../components/premium/SimpleWorkingOwnerDashboard';

// Mock the 3D simulation component to avoid WebGL issues in tests
vi.mock('../components/3d/MuJoCoQualityBuildingSimulation', () => ({
  default: ({ buildingData, onFloorSelect, onRobotSelect }) => (
    <div data-testid="building-simulation">
      <div>Building Simulation Mock</div>
      <div>Floors: {buildingData?.floors}</div>
      <div>Occupancy: {buildingData?.occupancyRate}%</div>
      <button onClick={() => onFloorSelect(1)}>Select Floor 1</button>
      <button onClick={() => onRobotSelect('robot-1')}>Select Robot 1</button>
    </div>
  )
}));

// Mock Recharts components
vi.mock('recharts', () => ({
  ResponsiveContainer: ({ children }) => <div data-testid="chart-container">{children}</div>,
  AreaChart: ({ children, data }) => (
    <div data-testid="area-chart">
      <div>Chart Data Points: {data?.length}</div>
      {children}
    </div>
  ),
  Area: () => <div data-testid="area" />,
  XAxis: ({ dataKey }) => <div data-testid="x-axis">X-Axis: {dataKey}</div>,
  YAxis: () => <div data-testid="y-axis" />,
  CartesianGrid: () => <div data-testid="grid" />,
  Tooltip: () => <div data-testid="tooltip" />
}));

describe('SimpleWorkingOwnerDashboard', () => {
  beforeEach(() => {
    // Clear any previous mocks
    vi.clearAllMocks();
  });

  it('renders the dashboard header correctly', () => {
    render(<SimpleWorkingOwnerDashboard />);
    
    expect(screen.getByText('QuantumEstate')).toBeInTheDocument();
    expect(screen.getByText('Owner Dashboard')).toBeInTheDocument();
    expect(screen.getByText('Live Data')).toBeInTheDocument();
  });

  it('displays all key metrics cards', () => {
    render(<SimpleWorkingOwnerDashboard />);
    
    expect(screen.getByText('Monthly Revenue')).toBeInTheDocument();
    expect(screen.getByText('Net Operating Income')).toBeInTheDocument();
    expect(screen.getByText('Portfolio Occupancy')).toBeInTheDocument();
    expect(screen.getByText('Portfolio Value')).toBeInTheDocument();
  });

  it('shows real-time data updates', async () => {
    render(<SimpleWorkingOwnerDashboard />);
    
    // Check that occupancy rate is displayed
    const occupancyElements = screen.getAllByText(/93\.\d%/);
    expect(occupancyElements.length).toBeGreaterThan(0);
    
    // Wait for potential data updates
    await waitFor(() => {
      const liveDataIndicator = screen.getByText('Live Data');
      expect(liveDataIndicator).toBeInTheDocument();
    });
  });

  it('renders the revenue trend chart', () => {
    render(<SimpleWorkingOwnerDashboard />);
    
    expect(screen.getByText('Revenue Trend')).toBeInTheDocument();
    expect(screen.getByTestId('chart-container')).toBeInTheDocument();
    expect(screen.getByTestId('area-chart')).toBeInTheDocument();
  });

  it('displays KPI progress bars with correct values', () => {
    render(<SimpleWorkingOwnerDashboard />);
    
    expect(screen.getByText('Occupancy Rate')).toBeInTheDocument();
    expect(screen.getByText('Energy Efficiency')).toBeInTheDocument();
    expect(screen.getAllByText('Tenant Satisfaction').length).toBeGreaterThan(0);
    
    expect(screen.getAllByText('94.2%').length).toBeGreaterThan(0);
    expect(screen.getAllByText('96.8%').length).toBeGreaterThan(0);
  });

  it('renders the 3D building simulation', () => {
    render(<SimpleWorkingOwnerDashboard />);
    
    expect(screen.getByText('Live Building Simulation')).toBeInTheDocument();
    expect(screen.getByTestId('building-simulation')).toBeInTheDocument();
    expect(screen.getByText('Building Simulation Mock')).toBeInTheDocument();
  });

  it('handles 3D simulation interactions', () => {
    const consoleSpy = vi.spyOn(console, 'log').mockImplementation(() => {});
    render(<SimpleWorkingOwnerDashboard />);
    
    const floorButton = screen.getByText('Select Floor 1');
    const robotButton = screen.getByText('Select Robot 1');
    
    fireEvent.click(floorButton);
    fireEvent.click(robotButton);
    
    expect(consoleSpy).toHaveBeenCalledWith('Selected floor:', 1);
    expect(consoleSpy).toHaveBeenCalledWith('Selected robot:', 'robot-1');
    
    consoleSpy.mockRestore();
  });

  it('displays ROI calculator component', () => {
    render(<SimpleWorkingOwnerDashboard />);
    
    expect(screen.getByText('ROI Calculator')).toBeInTheDocument();
    expect(screen.getByText('Quantified value delivery')).toBeInTheDocument();
  });

  it('shows success metrics', () => {
    render(<SimpleWorkingOwnerDashboard />);
    
    expect(screen.getByText('Success Metrics')).toBeInTheDocument();
  });

  it('displays value proposition cards', () => {
    render(<SimpleWorkingOwnerDashboard />);
    
    expect(screen.getByText('Energy Optimization')).toBeInTheDocument();
    expect(screen.getByText('Tenant Experience')).toBeInTheDocument();
    expect(screen.getAllByText('Operational Efficiency').length).toBeGreaterThan(0);
    expect(screen.getByText('Asset Value')).toBeInTheDocument();
  });

  it('shows competitive advantages', () => {
    render(<SimpleWorkingOwnerDashboard />);
    
    expect(screen.getByText('Why QuantumEstate Wins')).toBeInTheDocument();
    expect(screen.getByText('Competitive advantages that drive real results')).toBeInTheDocument();
  });

  it('displays implementation timeline', () => {
    render(<SimpleWorkingOwnerDashboard />);
    
    expect(screen.getByText('Implementation Roadmap')).toBeInTheDocument();
  });

  it('shows portfolio performance summary', () => {
    render(<SimpleWorkingOwnerDashboard />);
    
    expect(screen.getByText('Portfolio Performance')).toBeInTheDocument();
    expect(screen.getByText('Total Portfolio Value')).toBeInTheDocument();
  });

  it('has proper responsive layout classes', () => {
    const { container } = render(<SimpleWorkingOwnerDashboard />);
    
    // Check for responsive grid classes
    const gridElements = container.querySelectorAll('.grid');
    expect(gridElements.length).toBeGreaterThan(0);
    
    // Check for responsive column classes
    const responsiveElements = container.querySelectorAll('[class*="md:grid-cols"], [class*="lg:grid-cols"]');
    expect(responsiveElements.length).toBeGreaterThan(0);
  });

  it('applies custom className prop', () => {
    const customClass = 'custom-dashboard-class';
    const { container } = render(<SimpleWorkingOwnerDashboard className={customClass} />);
    
    expect(container.firstChild).toHaveClass(customClass);
  });
});

