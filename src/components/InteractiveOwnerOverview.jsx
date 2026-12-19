import { useState, useEffect } from 'react'
import { MetricCard } from '../ui/metric-card'
import { PremiumCard, PremiumCardHeader, PremiumCardTitle, PremiumCardContent } from '../ui/premium-card'
import { PremiumLineChart, PremiumAreaChart, PremiumPieChart } from '../ui/premium-chart'
import { StatusIndicator, StatusBadge } from '../ui/status-indicator'
import { PremiumButton } from '../ui/premium-button'
import { 
  DollarSign, 
  Users, 
  Zap, 
  Building, 
  TrendingUp,
  AlertTriangle,
  CheckCircle,
  Clock,
  Settings,
  Download,
  Filter,
  Calendar,
  Eye
} from 'lucide-react'

// Mock data that updates in real-time
const generateMockData = () => ({
  totalRevenue: 2847500 + Math.floor(Math.random() * 100000),
  netIncome: 1955100 + Math.floor(Math.random() * 50000),
  occupancyRate: 94.2 + (Math.random() - 0.5) * 2,
  avgRentPerSqFt: 45.5 + (Math.random() - 0.5) * 2,
  
  revenueData: [
    { name: 'Jan', revenue: 2400000, expenses: 1600000 },
    { name: 'Feb', revenue: 2300000, expenses: 1550000 },
    { name: 'Mar', revenue: 2500000, expenses: 1650000 },
    { name: 'Apr', revenue: 2700000, expenses: 1700000 },
    { name: 'May', revenue: 2600000, expenses: 1680000 },
    { name: 'Jun', revenue: 2847500, expenses: 1750000 },
  ],
  
  occupancyData: [
    { name: 'Jan', occupancy: 92.1, units: 184 },
    { name: 'Feb', occupancy: 91.8, units: 183 },
    { name: 'Mar', occupancy: 93.2, units: 186 },
    { name: 'Apr', occupancy: 94.1, units: 188 },
    { name: 'May', occupancy: 93.8, units: 187 },
    { name: 'Jun', occupancy: 94.2, units: 188 },
  ],
  
  energyData: [
    { name: 'Solar', value: 45, color: '#10b981' },
    { name: 'Grid', value: 35, color: '#f59e0b' },
    { name: 'Battery', value: 20, color: '#1e40af' },
  ],
  
  alerts: [
    {
      id: 1,
      type: 'warning',
      title: 'HVAC System Alert',
      description: 'Tower A - Floor 15 HVAC requires immediate attention',
      location: 'Tower A',
      time: '2 hours ago',
      priority: 'high'
    },
    {
      id: 2,
      type: 'info',
      title: 'High Energy Usage',
      description: 'Tower B energy consumption 15% above normal',
      location: 'Tower B',
      time: '4 hours ago',
      priority: 'medium'
    },
    {
      id: 3,
      type: 'success',
      title: 'Maintenance Completed',
      description: 'Elevator maintenance completed successfully',
      location: 'Tower A',
      time: '1 day ago',
      priority: 'low'
    }
  ]
})

export default function InteractiveOwnerOverview() {
  const [data, setData] = useState(generateMockData())
  const [selectedTimeRange, setSelectedTimeRange] = useState('30D')
  const [selectedBuilding, setSelectedBuilding] = useState('all')
  const [showFilters, setShowFilters] = useState(false)
  const [refreshing, setRefreshing] = useState(false)

  // Simulate real-time data updates
  useEffect(() => {
    const interval = setInterval(() => {
      setData(generateMockData())
    }, 30000) // Update every 30 seconds

    return () => clearInterval(interval)
  }, [])

  const handleRefresh = async () => {
    setRefreshing(true)
    // Simulate API call
    await new Promise(resolve => setTimeout(resolve, 1000))
    setData(generateMockData())
    setRefreshing(false)
  }

  const handleExportData = () => {
    // Simulate data export
    const dataStr = JSON.stringify(data, null, 2)
    const dataBlob = new Blob([dataStr], { type: 'application/json' })
    const url = URL.createObjectURL(dataBlob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'portfolio-data.json'
    link.click()
  }

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0,
    }).format(value)
  }

  const timeRanges = ['7D', '30D', '90D', '1Y']
  const buildings = [
    { value: 'all', label: 'All Buildings' },
    { value: 'tower-a', label: 'Quantum Tower A' },
    { value: 'tower-b', label: 'Quantum Tower B' },
    { value: 'plaza', label: 'Smart Plaza' }
  ]

  return (
    <div className="space-y-6">
      {/* Header with Controls */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Portfolio Overview</h1>
          <p className="text-gray-500 mt-1">Real-time performance metrics and analytics</p>
        </div>
        
        <div className="flex items-center gap-3">
          <div className="flex items-center bg-white border border-gray-200 rounded-lg p-1">
            {timeRanges.map((range) => (
              <button
                key={range}
                onClick={() => setSelectedTimeRange(range)}
                className={`px-3 py-1 text-sm font-medium rounded-md transition-all ${
                  selectedTimeRange === range
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'text-gray-600 hover:text-gray-900 hover:bg-gray-50'
                }`}
              >
                {range}
              </button>
            ))}
          </div>
          
          <PremiumButton
            variant="outline"
            size="sm"
            icon={Filter}
            onClick={() => setShowFilters(!showFilters)}
          >
            Filters
          </PremiumButton>
          
          <PremiumButton
            variant="outline"
            size="sm"
            icon={Download}
            onClick={handleExportData}
          >
            Export
          </PremiumButton>
          
          <PremiumButton
            variant="primary"
            size="sm"
            icon={refreshing ? undefined : TrendingUp}
            loading={refreshing}
            onClick={handleRefresh}
          >
            {refreshing ? 'Refreshing...' : 'Refresh'}
          </PremiumButton>
        </div>
      </div>

      {/* Filters Panel */}
      {showFilters && (
        <PremiumCard className="border-blue-200 bg-blue-50/50">
          <div className="flex flex-wrap items-center gap-4">
            <div className="flex items-center gap-2">
              <Building className="h-4 w-4 text-gray-500" />
              <select
                value={selectedBuilding}
                onChange={(e) => setSelectedBuilding(e.target.value)}
                className="border border-gray-300 rounded-md px-3 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                {buildings.map((building) => (
                  <option key={building.value} value={building.value}>
                    {building.label}
                  </option>
                ))}
              </select>
            </div>
            
            <div className="flex items-center gap-2">
              <Calendar className="h-4 w-4 text-gray-500" />
              <input
                type="date"
                className="border border-gray-300 rounded-md px-3 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <span className="text-gray-500">to</span>
              <input
                type="date"
                className="border border-gray-300 rounded-md px-3 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>
        </PremiumCard>
      )}

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <MetricCard
          title="Total Revenue"
          value={data.totalRevenue}
          change="+12.5%"
          changeType="positive"
          format="currency"
          icon={DollarSign}
          trend={[2400000, 2300000, 2500000, 2700000, 2600000, 2847500]}
        />
        
        <MetricCard
          title="Net Income"
          value={data.netIncome}
          change="+18.7%"
          changeType="positive"
          format="currency"
          icon={TrendingUp}
          trend={[800000, 750000, 850000, 1000000, 920000, 1097500]}
        />
        
        <MetricCard
          title="Occupancy Rate"
          value={data.occupancyRate}
          change="+2.1%"
          changeType="positive"
          format="percentage"
          icon={Users}
          trend={[92.1, 91.8, 93.2, 94.1, 93.8, 94.2]}
        />
        
        <MetricCard
          title="Avg Rent/SqFt"
          value={data.avgRentPerSqFt}
          change="+5.8%"
          changeType="positive"
          format="currency"
          icon={Building}
          trend={[43.2, 43.8, 44.1, 44.5, 45.1, 45.5]}
        />
      </div>

      {/* Charts Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Revenue & Expenses Chart */}
        <PremiumCard variant="elevated">
          <PremiumCardHeader>
            <div className="flex items-center justify-between">
              <div>
                <PremiumCardTitle>Revenue & Expenses</PremiumCardTitle>
                <p className="text-sm text-gray-500 mt-1">Monthly financial performance</p>
              </div>
              <PremiumButton variant="ghost" size="sm" icon={Eye}>
                View Details
              </PremiumButton>
            </div>
          </PremiumCardHeader>
          <PremiumCardContent>
            <PremiumAreaChart
              data={data.revenueData}
              height={300}
              areas={[
                { dataKey: 'revenue', color: '#10b981', stackId: '1' },
                { dataKey: 'expenses', color: '#ef4444', stackId: '2' }
              ]}
              formatter={formatCurrency}
            />
          </PremiumCardContent>
        </PremiumCard>

        {/* Occupancy Trend Chart */}
        <PremiumCard variant="elevated">
          <PremiumCardHeader>
            <div className="flex items-center justify-between">
              <div>
                <PremiumCardTitle>Occupancy Trend</PremiumCardTitle>
                <p className="text-sm text-gray-500 mt-1">Monthly occupancy rate and unit count</p>
              </div>
              <PremiumButton variant="ghost" size="sm" icon={Eye}>
                View Details
              </PremiumButton>
            </div>
          </PremiumCardHeader>
          <PremiumCardContent>
            <PremiumLineChart
              data={data.occupancyData}
              height={300}
              lines={[
                { dataKey: 'occupancy', color: '#1e40af' }
              ]}
              formatter={(value) => `${value}%`}
            />
          </PremiumCardContent>
        </PremiumCard>
      </div>

      {/* Bottom Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Energy Sources */}
        <PremiumCard variant="elevated">
          <PremiumCardHeader>
            <PremiumCardTitle>Energy Sources</PremiumCardTitle>
            <p className="text-sm text-gray-500">Current energy distribution</p>
          </PremiumCardHeader>
          <PremiumCardContent>
            <PremiumPieChart
              data={data.energyData}
              height={250}
              showLegend={false}
            />
            <div className="mt-4 space-y-2">
              {data.energyData.map((item, index) => (
                <div key={index} className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div 
                      className="w-3 h-3 rounded-full" 
                      style={{ backgroundColor: item.color }}
                    />
                    <span className="text-sm font-medium">{item.name}</span>
                  </div>
                  <span className="text-sm font-bold">{item.value}%</span>
                </div>
              ))}
            </div>
          </PremiumCardContent>
        </PremiumCard>

        {/* Building Performance */}
        <PremiumCard variant="elevated">
          <PremiumCardHeader>
            <PremiumCardTitle>Building Performance</PremiumCardTitle>
            <p className="text-sm text-gray-500">Key operational metrics</p>
          </PremiumCardHeader>
          <PremiumCardContent>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium">Energy Efficiency</span>
                <div className="flex items-center gap-2">
                  <div className="w-24 bg-gray-200 rounded-full h-2">
                    <div className="bg-green-500 h-2 rounded-full" style={{ width: '92.5%' }}></div>
                  </div>
                  <span className="text-sm font-bold">92.5%</span>
                </div>
              </div>
              
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium">System Uptime</span>
                <div className="flex items-center gap-2">
                  <div className="w-24 bg-gray-200 rounded-full h-2">
                    <div className="bg-blue-500 h-2 rounded-full" style={{ width: '99.2%' }}></div>
                  </div>
                  <span className="text-sm font-bold">99.2%</span>
                </div>
              </div>
              
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium">Tenant Satisfaction</span>
                <div className="flex items-center gap-2">
                  <div className="w-24 bg-gray-200 rounded-full h-2">
                    <div className="bg-amber-500 h-2 rounded-full" style={{ width: '92%' }}></div>
                  </div>
                  <span className="text-sm font-bold">4.6/5.0</span>
                </div>
              </div>
              
              <div className="pt-4 border-t border-gray-200">
                <div className="grid grid-cols-2 gap-4 text-center">
                  <div>
                    <p className="text-2xl font-bold text-green-600">87</p>
                    <p className="text-xs text-gray-500">Tasks Completed</p>
                  </div>
                  <div>
                    <p className="text-2xl font-bold text-amber-600">23</p>
                    <p className="text-xs text-gray-500">Open Requests</p>
                  </div>
                </div>
              </div>
            </div>
          </PremiumCardContent>
        </PremiumCard>

        {/* Recent Alerts */}
        <PremiumCard variant="elevated">
          <PremiumCardHeader>
            <div className="flex items-center justify-between">
              <div>
                <PremiumCardTitle>Recent Alerts</PremiumCardTitle>
                <p className="text-sm text-gray-500">Latest system notifications</p>
              </div>
              <StatusIndicator status="active" label="Live" showPulse={true} />
            </div>
          </PremiumCardHeader>
          <PremiumCardContent>
            <div className="space-y-4">
              {data.alerts.map((alert) => (
                <div key={alert.id} className="flex items-start gap-3 p-3 rounded-lg bg-gray-50 hover:bg-gray-100 transition-colors cursor-pointer">
                  <div className="flex-shrink-0 mt-0.5">
                    {alert.type === 'warning' && <AlertTriangle className="h-4 w-4 text-amber-500" />}
                    {alert.type === 'info' && <Clock className="h-4 w-4 text-blue-500" />}
                    {alert.type === 'success' && <CheckCircle className="h-4 w-4 text-green-500" />}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between">
                      <p className="text-sm font-medium text-gray-900 truncate">{alert.title}</p>
                      <StatusBadge status={alert.priority === 'high' ? 'error' : alert.priority === 'medium' ? 'warning' : 'success'} size="sm" />
                    </div>
                    <p className="text-xs text-gray-500 mt-1">{alert.description}</p>
                    <div className="flex items-center justify-between mt-2">
                      <span className="text-xs text-gray-400">{alert.location}</span>
                      <span className="text-xs text-gray-400">{alert.time}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-4">
              <PremiumButton variant="ghost" size="sm" className="w-full">
                View All Alerts
              </PremiumButton>
            </div>
          </PremiumCardContent>
        </PremiumCard>
      </div>
    </div>
  )
}

