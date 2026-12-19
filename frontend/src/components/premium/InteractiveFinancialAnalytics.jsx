import { useState, useEffect } from 'react'
import { PremiumCard, PremiumCardHeader, PremiumCardTitle, PremiumCardContent } from '../ui/premium-card'
import { PremiumLineChart, PremiumBarChart, PremiumAreaChart } from '../ui/premium-chart'
import { MetricCard } from '../ui/metric-card'
import { PremiumButton } from '../ui/premium-button'
import { StatusBadge } from '../ui/status-indicator'
import { 
  DollarSign, 
  TrendingUp, 
  TrendingDown,
  PieChart,
  BarChart3,
  Download,
  Filter,
  Calendar,
  Plus,
  Edit,
  Trash2,
  Eye,
  FileText,
  Calculator
} from 'lucide-react'

// Mock financial data
const generateFinancialData = () => ({
  monthlyRevenue: [
    { name: 'Jan', rental: 1800000, parking: 120000, amenities: 80000, other: 50000, total: 2050000 },
    { name: 'Feb', rental: 1750000, parking: 115000, amenities: 75000, other: 45000, total: 1985000 },
    { name: 'Mar', rental: 1900000, parking: 125000, amenities: 85000, other: 55000, total: 2165000 },
    { name: 'Apr', rental: 2000000, parking: 130000, amenities: 90000, other: 60000, total: 2280000 },
    { name: 'May', rental: 1950000, parking: 128000, amenities: 88000, other: 58000, total: 2224000 },
    { name: 'Jun', rental: 2100000, parking: 135000, amenities: 95000, other: 65000, total: 2395000 },
  ],
  
  expenses: [
    { name: 'Jan', maintenance: 300000, utilities: 250000, staff: 180000, insurance: 120000, other: 150000 },
    { name: 'Feb', maintenance: 280000, utilities: 240000, staff: 180000, insurance: 120000, other: 140000 },
    { name: 'Mar', maintenance: 320000, utilities: 260000, staff: 185000, insurance: 120000, other: 160000 },
    { name: 'Apr', maintenance: 350000, utilities: 270000, staff: 185000, insurance: 125000, other: 170000 },
    { name: 'May', maintenance: 330000, utilities: 265000, staff: 190000, insurance: 125000, other: 165000 },
    { name: 'Jun', maintenance: 380000, utilities: 280000, staff: 190000, insurance: 125000, other: 175000 },
  ],
  
  profitability: [
    { name: 'Jan', revenue: 2050000, expenses: 1000000, profit: 1050000, margin: 51.2 },
    { name: 'Feb', revenue: 1985000, expenses: 960000, profit: 1025000, margin: 51.6 },
    { name: 'Mar', revenue: 2165000, expenses: 1045000, profit: 1120000, margin: 51.7 },
    { name: 'Apr', revenue: 2280000, expenses: 1100000, profit: 1180000, margin: 51.8 },
    { name: 'May', revenue: 2224000, expenses: 1075000, profit: 1149000, margin: 51.7 },
    { name: 'Jun', revenue: 2395000, expenses: 1150000, profit: 1245000, margin: 52.0 },
  ],
  
  tenantAnalysis: [
    { category: 'Residential', units: 150, revenue: 1800000, avgRent: 12000 },
    { category: 'Commercial', units: 25, revenue: 450000, avgRent: 18000 },
    { category: 'Retail', units: 15, revenue: 225000, avgRent: 15000 },
    { category: 'Parking', units: 200, revenue: 135000, avgRent: 675 },
  ],
  
  budgetVsActual: [
    { name: 'Q1', budget: 6200000, actual: 6200000, variance: 0 },
    { name: 'Q2', budget: 6500000, actual: 6899000, variance: 6.1 },
    { name: 'Q3', budget: 6800000, actual: 0, variance: 0 }, // Future
    { name: 'Q4', budget: 7000000, actual: 0, variance: 0 }, // Future
  ]
})

export default function InteractiveFinancialAnalytics() {
  const [data, setData] = useState(generateFinancialData())
  const [selectedView, setSelectedView] = useState('overview')
  const [selectedPeriod, setSelectedPeriod] = useState('monthly')
  const [showAddExpense, setShowAddExpense] = useState(false)
  const [selectedMetric, setSelectedMetric] = useState('revenue')
  const [newExpense, setNewExpense] = useState({
    category: '',
    amount: '',
    description: '',
    date: new Date().toISOString().split('T')[0]
  })

  const views = [
    { id: 'overview', label: 'Overview', icon: PieChart },
    { id: 'revenue', label: 'Revenue Analysis', icon: TrendingUp },
    { id: 'expenses', label: 'Expense Tracking', icon: TrendingDown },
    { id: 'profitability', label: 'Profitability', icon: BarChart3 },
    { id: 'budget', label: 'Budget vs Actual', icon: Calculator },
  ]

  const periods = ['daily', 'weekly', 'monthly', 'quarterly', 'yearly']

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0,
    }).format(value)
  }

  const handleAddExpense = () => {
    if (newExpense.category && newExpense.amount) {
      // Simulate adding expense
      console.log('Adding expense:', newExpense)
      setNewExpense({
        category: '',
        amount: '',
        description: '',
        date: new Date().toISOString().split('T')[0]
      })
      setShowAddExpense(false)
      // In real app, would update data
    }
  }

  const generateReport = () => {
    // Simulate report generation
    const reportData = {
      period: selectedPeriod,
      view: selectedView,
      generatedAt: new Date().toISOString(),
      data: data
    }
    
    const dataStr = JSON.stringify(reportData, null, 2)
    const dataBlob = new Blob([dataStr], { type: 'application/json' })
    const url = URL.createObjectURL(dataBlob)
    const link = document.createElement('a')
    link.href = url
    link.download = `financial-report-${selectedView}-${Date.now()}.json`
    link.click()
  }

  const currentMonthRevenue = data.monthlyRevenue[data.monthlyRevenue.length - 1]?.total || 0
  const currentMonthExpenses = data.expenses[data.expenses.length - 1]
  const totalExpenses = currentMonthExpenses ? Object.values(currentMonthExpenses).slice(1).reduce((a, b) => a + b, 0) : 0
  const currentProfit = currentMonthRevenue - totalExpenses
  const profitMargin = currentMonthRevenue > 0 ? (currentProfit / currentMonthRevenue) * 100 : 0

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Financial Analytics</h1>
          <p className="text-gray-500 mt-1">Comprehensive financial performance and analysis</p>
        </div>
        
        <div className="flex items-center gap-3">
          <select
            value={selectedPeriod}
            onChange={(e) => setSelectedPeriod(e.target.value)}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            {periods.map((period) => (
              <option key={period} value={period}>
                {period.charAt(0).toUpperCase() + period.slice(1)}
              </option>
            ))}
          </select>
          
          <PremiumButton
            variant="outline"
            size="sm"
            icon={Plus}
            onClick={() => setShowAddExpense(true)}
          >
            Add Expense
          </PremiumButton>
          
          <PremiumButton
            variant="outline"
            size="sm"
            icon={FileText}
            onClick={generateReport}
          >
            Generate Report
          </PremiumButton>
        </div>
      </div>

      {/* View Navigation */}
      <div className="flex flex-wrap gap-2">
        {views.map((view) => {
          const Icon = view.icon
          return (
            <button
              key={view.id}
              onClick={() => setSelectedView(view.id)}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                selectedView === view.id
                  ? 'bg-blue-600 text-white shadow-sm'
                  : 'bg-white text-gray-600 border border-gray-200 hover:bg-gray-50'
              }`}
            >
              <Icon className="h-4 w-4" />
              {view.label}
            </button>
          )
        })}
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <MetricCard
          title="Monthly Revenue"
          value={currentMonthRevenue}
          change="+7.6%"
          changeType="positive"
          format="currency"
          icon={DollarSign}
        />
        
        <MetricCard
          title="Monthly Expenses"
          value={totalExpenses}
          change="+3.2%"
          changeType="negative"
          format="currency"
          icon={TrendingDown}
        />
        
        <MetricCard
          title="Net Profit"
          value={currentProfit}
          change="+12.4%"
          changeType="positive"
          format="currency"
          icon={TrendingUp}
        />
        
        <MetricCard
          title="Profit Margin"
          value={profitMargin}
          change="+2.1%"
          changeType="positive"
          format="percentage"
          icon={BarChart3}
        />
      </div>

      {/* Main Content Based on Selected View */}
      {selectedView === 'overview' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <PremiumCard variant="elevated">
            <PremiumCardHeader>
              <PremiumCardTitle>Revenue Breakdown</PremiumCardTitle>
              <p className="text-sm text-gray-500">Monthly revenue by category</p>
            </PremiumCardHeader>
            <PremiumCardContent>
              <PremiumAreaChart
                data={data.monthlyRevenue}
                height={300}
                areas={[
                  { dataKey: 'rental', color: '#1e40af', stackId: '1' },
                  { dataKey: 'parking', color: '#10b981', stackId: '1' },
                  { dataKey: 'amenities', color: '#f59e0b', stackId: '1' },
                  { dataKey: 'other', color: '#ef4444', stackId: '1' }
                ]}
                formatter={formatCurrency}
              />
            </PremiumCardContent>
          </PremiumCard>

          <PremiumCard variant="elevated">
            <PremiumCardHeader>
              <PremiumCardTitle>Expense Categories</PremiumCardTitle>
              <p className="text-sm text-gray-500">Monthly expenses breakdown</p>
            </PremiumCardHeader>
            <PremiumCardContent>
              <PremiumAreaChart
                data={data.expenses}
                height={300}
                areas={[
                  { dataKey: 'maintenance', color: '#ef4444', stackId: '1' },
                  { dataKey: 'utilities', color: '#f59e0b', stackId: '1' },
                  { dataKey: 'staff', color: '#10b981', stackId: '1' },
                  { dataKey: 'insurance', color: '#1e40af', stackId: '1' },
                  { dataKey: 'other', color: '#7c3aed', stackId: '1' }
                ]}
                formatter={formatCurrency}
              />
            </PremiumCardContent>
          </PremiumCard>
        </div>
      )}

      {selectedView === 'revenue' && (
        <div className="space-y-6">
          <PremiumCard variant="elevated">
            <PremiumCardHeader>
              <PremiumCardTitle>Revenue Analysis</PremiumCardTitle>
              <p className="text-sm text-gray-500">Detailed revenue breakdown and trends</p>
            </PremiumCardHeader>
            <PremiumCardContent>
              <PremiumLineChart
                data={data.monthlyRevenue}
                height={400}
                lines={[
                  { dataKey: 'rental', color: '#1e40af' },
                  { dataKey: 'parking', color: '#10b981' },
                  { dataKey: 'amenities', color: '#f59e0b' },
                  { dataKey: 'total', color: '#ef4444' }
                ]}
                formatter={formatCurrency}
              />
            </PremiumCardContent>
          </PremiumCard>

          <PremiumCard variant="elevated">
            <PremiumCardHeader>
              <PremiumCardTitle>Tenant Category Analysis</PremiumCardTitle>
              <p className="text-sm text-gray-500">Revenue and occupancy by tenant type</p>
            </PremiumCardHeader>
            <PremiumCardContent>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-gray-200">
                      <th className="text-left py-3 px-4 font-medium text-gray-900">Category</th>
                      <th className="text-right py-3 px-4 font-medium text-gray-900">Units</th>
                      <th className="text-right py-3 px-4 font-medium text-gray-900">Revenue</th>
                      <th className="text-right py-3 px-4 font-medium text-gray-900">Avg Rent</th>
                      <th className="text-center py-3 px-4 font-medium text-gray-900">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.tenantAnalysis.map((tenant, index) => (
                      <tr key={index} className="border-b border-gray-100 hover:bg-gray-50">
                        <td className="py-3 px-4 font-medium">{tenant.category}</td>
                        <td className="py-3 px-4 text-right">{tenant.units}</td>
                        <td className="py-3 px-4 text-right font-medium text-green-600">
                          {formatCurrency(tenant.revenue)}
                        </td>
                        <td className="py-3 px-4 text-right">{formatCurrency(tenant.avgRent)}</td>
                        <td className="py-3 px-4 text-center">
                          <div className="flex items-center justify-center gap-2">
                            <button className="p-1 text-blue-600 hover:bg-blue-50 rounded">
                              <Eye className="h-4 w-4" />
                            </button>
                            <button className="p-1 text-gray-600 hover:bg-gray-50 rounded">
                              <Edit className="h-4 w-4" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </PremiumCardContent>
          </PremiumCard>
        </div>
      )}

      {selectedView === 'profitability' && (
        <PremiumCard variant="elevated">
          <PremiumCardHeader>
            <PremiumCardTitle>Profitability Analysis</PremiumCardTitle>
            <p className="text-sm text-gray-500">Revenue, expenses, and profit margins over time</p>
          </PremiumCardHeader>
          <PremiumCardContent>
            <PremiumBarChart
              data={data.profitability}
              height={400}
              bars={[
                { dataKey: 'revenue', color: '#10b981' },
                { dataKey: 'expenses', color: '#ef4444' },
                { dataKey: 'profit', color: '#1e40af' }
              ]}
              formatter={formatCurrency}
            />
            <div className="mt-6 grid grid-cols-1 md:grid-cols-3 gap-4">
              {data.profitability.slice(-3).map((item, index) => (
                <div key={index} className="bg-gray-50 rounded-lg p-4">
                  <h4 className="font-medium text-gray-900 mb-2">{item.name}</h4>
                  <div className="space-y-1 text-sm">
                    <div className="flex justify-between">
                      <span className="text-gray-600">Margin:</span>
                      <span className="font-medium text-blue-600">{item.margin}%</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-600">Profit:</span>
                      <span className="font-medium text-green-600">{formatCurrency(item.profit)}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </PremiumCardContent>
        </PremiumCard>
      )}

      {/* Add Expense Modal */}
      {showAddExpense && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <PremiumCard className="w-full max-w-md mx-4">
            <PremiumCardHeader>
              <PremiumCardTitle>Add New Expense</PremiumCardTitle>
              <p className="text-sm text-gray-500">Record a new expense transaction</p>
            </PremiumCardHeader>
            <PremiumCardContent>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Category</label>
                  <select
                    value={newExpense.category}
                    onChange={(e) => setNewExpense({...newExpense, category: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    <option value="">Select category</option>
                    <option value="maintenance">Maintenance</option>
                    <option value="utilities">Utilities</option>
                    <option value="staff">Staff</option>
                    <option value="insurance">Insurance</option>
                    <option value="other">Other</option>
                  </select>
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Amount</label>
                  <input
                    type="number"
                    value={newExpense.amount}
                    onChange={(e) => setNewExpense({...newExpense, amount: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    placeholder="0.00"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
                  <textarea
                    value={newExpense.description}
                    onChange={(e) => setNewExpense({...newExpense, description: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    rows="3"
                    placeholder="Expense description..."
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Date</label>
                  <input
                    type="date"
                    value={newExpense.date}
                    onChange={(e) => setNewExpense({...newExpense, date: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </div>
              
              <div className="flex gap-3 mt-6">
                <PremiumButton
                  variant="outline"
                  className="flex-1"
                  onClick={() => setShowAddExpense(false)}
                >
                  Cancel
                </PremiumButton>
                <PremiumButton
                  variant="primary"
                  className="flex-1"
                  onClick={handleAddExpense}
                >
                  Add Expense
                </PremiumButton>
              </div>
            </PremiumCardContent>
          </PremiumCard>
        </div>
      )}
    </div>
  )
}

