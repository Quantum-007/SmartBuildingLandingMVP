import { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { 
  LineChart, 
  Line, 
  AreaChart, 
  Area, 
  BarChart, 
  Bar, 
  PieChart, 
  Pie, 
  Cell,
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  Legend, 
  ResponsiveContainer 
} from 'recharts'
import { 
  DollarSign, 
  Users, 
  Building, 
  Zap, 
  TrendingUp, 
  TrendingDown,
  AlertTriangle,
  CheckCircle,
  Clock,
  ArrowUpRight,
  ArrowDownRight,
  Calendar,
  MapPin
} from 'lucide-react'

export default function OwnerOverview({ buildings, selectedBuilding }) {
  const [dashboardData, setDashboardData] = useState(null)
  const [timeRange, setTimeRange] = useState('30d')

  useEffect(() => {
    loadDashboardData()
  }, [selectedBuilding, timeRange])

  const loadDashboardData = async () => {
    // Mock data - replace with actual API calls
    const mockData = {
      overview: {
        totalRevenue: 2847500,
        monthlyRevenue: 237292,
        revenueGrowth: 12.5,
        totalExpenses: 892400,
        monthlyExpenses: 74367,
        expenseGrowth: -3.2,
        netIncome: 1955100,
        netIncomeGrowth: 18.7,
        occupancyRate: 94.2,
        occupancyGrowth: 2.1,
        totalUnits: 450,
        occupiedUnits: 424,
        avgRentPerSqFt: 45.50,
        rentGrowth: 5.8
      },
      revenueChart: [
        { month: 'Jan', revenue: 220000, expenses: 68000, net: 152000 },
        { month: 'Feb', revenue: 225000, expenses: 71000, net: 154000 },
        { month: 'Mar', revenue: 230000, expenses: 69500, net: 160500 },
        { month: 'Apr', revenue: 235000, expenses: 72000, net: 163000 },
        { month: 'May', revenue: 240000, expenses: 74000, net: 166000 },
        { month: 'Jun', revenue: 237292, expenses: 74367, net: 162925 }
      ],
      occupancyTrend: [
        { month: 'Jan', occupancy: 91.2, units: 411 },
        { month: 'Feb', occupancy: 92.1, units: 414 },
        { month: 'Mar', occupancy: 93.5, units: 421 },
        { month: 'Apr', occupancy: 94.8, units: 427 },
        { month: 'May', occupancy: 93.9, units: 423 },
        { month: 'Jun', occupancy: 94.2, units: 424 }
      ],
      energyData: [
        { name: 'Solar', value: 45, color: '#10B981' },
        { name: 'Grid', value: 35, color: '#3B82F6' },
        { name: 'Battery', value: 20, color: '#8B5CF6' }
      ],
      buildingPerformance: {
        maintenanceRequests: 23,
        urgentIssues: 3,
        completedTasks: 87,
        energyEfficiency: 92.5,
        tenantSatisfaction: 4.6,
        systemUptime: 99.2
      },
      alerts: [
        {
          id: 1,
          type: 'urgent',
          title: 'HVAC System Alert',
          description: 'Tower A - Floor 15 HVAC requires immediate attention',
          time: '2 hours ago',
          building: 'Tower A'
        },
        {
          id: 2,
          type: 'warning',
          title: 'High Energy Usage',
          description: 'Tower B energy consumption 15% above normal',
          time: '4 hours ago',
          building: 'Tower B'
        },
        {
          id: 3,
          type: 'info',
          title: 'Maintenance Scheduled',
          description: 'Elevator maintenance scheduled for tomorrow',
          time: '1 day ago',
          building: 'Tower A'
        }
      ]
    }

    setDashboardData(mockData)
  }

  if (!dashboardData) {
    return <div>Loading...</div>
  }

  const { overview, revenueChart, occupancyTrend, energyData, buildingPerformance, alerts } = dashboardData

  const formatCurrency = (amount) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0
    }).format(amount)
  }

  const formatPercentage = (value) => {
    return `${value > 0 ? '+' : ''}${value.toFixed(1)}%`
  }

  const getAlertIcon = (type) => {
    switch (type) {
      case 'urgent':
        return <AlertTriangle className="h-4 w-4 text-red-500" />
      case 'warning':
        return <Clock className="h-4 w-4 text-yellow-500" />
      default:
        return <CheckCircle className="h-4 w-4 text-blue-500" />
    }
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Portfolio Overview</h2>
          <p className="text-muted-foreground">
            {selectedBuilding ? `${selectedBuilding.name} Performance` : 'All Buildings Performance'}
          </p>
        </div>
        <div className="flex items-center space-x-2">
          <Button 
            variant={timeRange === '7d' ? 'default' : 'outline'} 
            size="sm"
            onClick={() => setTimeRange('7d')}
          >
            7D
          </Button>
          <Button 
            variant={timeRange === '30d' ? 'default' : 'outline'} 
            size="sm"
            onClick={() => setTimeRange('30d')}
          >
            30D
          </Button>
          <Button 
            variant={timeRange === '90d' ? 'default' : 'outline'} 
            size="sm"
            onClick={() => setTimeRange('90d')}
          >
            90D
          </Button>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Revenue</CardTitle>
            <DollarSign className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{formatCurrency(overview.totalRevenue)}</div>
            <div className="flex items-center text-xs text-muted-foreground">
              {overview.revenueGrowth > 0 ? (
                <ArrowUpRight className="h-3 w-3 text-green-500 mr-1" />
              ) : (
                <ArrowDownRight className="h-3 w-3 text-red-500 mr-1" />
              )}
              <span className={overview.revenueGrowth > 0 ? 'text-green-500' : 'text-red-500'}>
                {formatPercentage(overview.revenueGrowth)}
              </span>
              <span className="ml-1">from last month</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Net Income</CardTitle>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{formatCurrency(overview.netIncome)}</div>
            <div className="flex items-center text-xs text-muted-foreground">
              <ArrowUpRight className="h-3 w-3 text-green-500 mr-1" />
              <span className="text-green-500">
                {formatPercentage(overview.netIncomeGrowth)}
              </span>
              <span className="ml-1">from last month</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Occupancy Rate</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{overview.occupancyRate}%</div>
            <div className="flex items-center text-xs text-muted-foreground">
              <ArrowUpRight className="h-3 w-3 text-green-500 mr-1" />
              <span className="text-green-500">
                {formatPercentage(overview.occupancyGrowth)}
              </span>
              <span className="ml-1">from last month</span>
            </div>
            <Progress value={overview.occupancyRate} className="mt-2" />
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Avg Rent/SqFt</CardTitle>
            <Building className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">${overview.avgRentPerSqFt}</div>
            <div className="flex items-center text-xs text-muted-foreground">
              <ArrowUpRight className="h-3 w-3 text-green-500 mr-1" />
              <span className="text-green-500">
                {formatPercentage(overview.rentGrowth)}
              </span>
              <span className="ml-1">from last month</span>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Revenue Trend */}
        <Card>
          <CardHeader>
            <CardTitle>Revenue & Expenses</CardTitle>
            <CardDescription>Monthly financial performance</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={revenueChart}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="month" />
                <YAxis />
                <Tooltip formatter={(value) => formatCurrency(value)} />
                <Legend />
                <Area 
                  type="monotone" 
                  dataKey="revenue" 
                  stackId="1" 
                  stroke="#10B981" 
                  fill="#10B981" 
                  fillOpacity={0.6}
                  name="Revenue"
                />
                <Area 
                  type="monotone" 
                  dataKey="expenses" 
                  stackId="2" 
                  stroke="#EF4444" 
                  fill="#EF4444" 
                  fillOpacity={0.6}
                  name="Expenses"
                />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* Occupancy Trend */}
        <Card>
          <CardHeader>
            <CardTitle>Occupancy Trend</CardTitle>
            <CardDescription>Monthly occupancy rate and unit count</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={occupancyTrend}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="month" />
                <YAxis yAxisId="left" />
                <YAxis yAxisId="right" orientation="right" />
                <Tooltip />
                <Legend />
                <Bar 
                  yAxisId="right"
                  dataKey="units" 
                  fill="#3B82F6" 
                  fillOpacity={0.3}
                  name="Occupied Units"
                />
                <Line 
                  yAxisId="left"
                  type="monotone" 
                  dataKey="occupancy" 
                  stroke="#10B981" 
                  strokeWidth={3}
                  name="Occupancy %"
                />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Bottom Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Energy Distribution */}
        <Card>
          <CardHeader>
            <CardTitle>Energy Sources</CardTitle>
            <CardDescription>Current energy distribution</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={200}>
              <PieChart>
                <Pie
                  data={energyData}
                  cx="50%"
                  cy="50%"
                  innerRadius={40}
                  outerRadius={80}
                  paddingAngle={5}
                  dataKey="value"
                >
                  {energyData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip formatter={(value) => `${value}%`} />
              </PieChart>
            </ResponsiveContainer>
            <div className="space-y-2 mt-4">
              {energyData.map((item, index) => (
                <div key={index} className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <div 
                      className="w-3 h-3 rounded-full" 
                      style={{ backgroundColor: item.color }}
                    />
                    <span className="text-sm">{item.name}</span>
                  </div>
                  <span className="text-sm font-medium">{item.value}%</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Building Performance */}
        <Card>
          <CardHeader>
            <CardTitle>Building Performance</CardTitle>
            <CardDescription>Key operational metrics</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm">Energy Efficiency</span>
              <span className="text-sm font-medium">{buildingPerformance.energyEfficiency}%</span>
            </div>
            <Progress value={buildingPerformance.energyEfficiency} />
            
            <div className="flex items-center justify-between">
              <span className="text-sm">System Uptime</span>
              <span className="text-sm font-medium">{buildingPerformance.systemUptime}%</span>
            </div>
            <Progress value={buildingPerformance.systemUptime} />
            
            <div className="flex items-center justify-between">
              <span className="text-sm">Tenant Satisfaction</span>
              <span className="text-sm font-medium">{buildingPerformance.tenantSatisfaction}/5.0</span>
            </div>
            <Progress value={(buildingPerformance.tenantSatisfaction / 5) * 100} />
            
            <div className="grid grid-cols-2 gap-4 pt-2">
              <div className="text-center">
                <div className="text-2xl font-bold text-green-600">{buildingPerformance.completedTasks}</div>
                <div className="text-xs text-muted-foreground">Tasks Completed</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-orange-600">{buildingPerformance.maintenanceRequests}</div>
                <div className="text-xs text-muted-foreground">Open Requests</div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Recent Alerts */}
        <Card>
          <CardHeader>
            <CardTitle>Recent Alerts</CardTitle>
            <CardDescription>Latest system notifications</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {alerts.map((alert) => (
                <div key={alert.id} className="flex items-start space-x-3 p-3 rounded-lg border">
                  {getAlertIcon(alert.type)}
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium">{alert.title}</p>
                    <p className="text-xs text-muted-foreground">{alert.description}</p>
                    <div className="flex items-center space-x-2 mt-1">
                      <Badge variant="outline" className="text-xs">
                        <MapPin className="h-3 w-3 mr-1" />
                        {alert.building}
                      </Badge>
                      <span className="text-xs text-muted-foreground">{alert.time}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

