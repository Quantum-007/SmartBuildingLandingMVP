import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { 
  BarChart, 
  Bar, 
  LineChart, 
  Line, 
  AreaChart, 
  Area,
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  Legend, 
  ResponsiveContainer 
} from 'recharts'
import { 
  DollarSign, 
  TrendingUp, 
  TrendingDown, 
  PieChart, 
  Calculator,
  Download,
  Calendar
} from 'lucide-react'

export default function FinancialAnalytics({ buildings, selectedBuilding }) {
  // Mock financial data
  const financialData = {
    summary: {
      totalRevenue: 2847500,
      totalExpenses: 892400,
      netIncome: 1955100,
      profitMargin: 68.7,
      roi: 15.2,
      cashFlow: 1755100
    },
    monthlyData: [
      { month: 'Jan', revenue: 220000, expenses: 68000, rent: 180000, utilities: 25000, maintenance: 15000, other: 28000 },
      { month: 'Feb', revenue: 225000, expenses: 71000, rent: 185000, utilities: 27000, maintenance: 18000, other: 26000 },
      { month: 'Mar', revenue: 230000, expenses: 69500, rent: 190000, utilities: 24000, maintenance: 12000, other: 33500 },
      { month: 'Apr', revenue: 235000, expenses: 72000, rent: 195000, utilities: 26000, maintenance: 20000, other: 26000 },
      { month: 'May', revenue: 240000, expenses: 74000, rent: 200000, utilities: 28000, maintenance: 22000, other: 24000 },
      { month: 'Jun', revenue: 237292, expenses: 74367, rent: 197000, utilities: 27000, maintenance: 19000, other: 28367 }
    ],
    expenseBreakdown: [
      { category: 'Utilities', amount: 157000, percentage: 17.6, color: '#3B82F6' },
      { category: 'Maintenance', amount: 106000, percentage: 11.9, color: '#10B981' },
      { category: 'Insurance', amount: 89000, percentage: 10.0, color: '#F59E0B' },
      { category: 'Property Tax', amount: 125000, percentage: 14.0, color: '#EF4444' },
      { category: 'Management', amount: 95000, percentage: 10.6, color: '#8B5CF6' },
      { category: 'Marketing', amount: 45000, percentage: 5.0, color: '#EC4899' },
      { category: 'Other', amount: 275400, percentage: 30.9, color: '#6B7280' }
    ]
  }

  const formatCurrency = (amount) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0
    }).format(amount)
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Financial Analytics</h2>
          <p className="text-muted-foreground">
            Comprehensive financial performance and reporting
          </p>
        </div>
        <div className="flex items-center space-x-2">
          <Button variant="outline" size="sm">
            <Calendar className="h-4 w-4 mr-2" />
            Date Range
          </Button>
          <Button variant="outline" size="sm">
            <Download className="h-4 w-4 mr-2" />
            Export
          </Button>
        </div>
      </div>

      {/* Financial Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Revenue</CardTitle>
            <DollarSign className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{formatCurrency(financialData.summary.totalRevenue)}</div>
            <p className="text-xs text-muted-foreground">
              +12.5% from last year
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Net Income</CardTitle>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{formatCurrency(financialData.summary.netIncome)}</div>
            <p className="text-xs text-muted-foreground">
              +18.7% from last year
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Profit Margin</CardTitle>
            <Calculator className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{financialData.summary.profitMargin}%</div>
            <p className="text-xs text-muted-foreground">
              +2.3% from last year
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Revenue vs Expenses Chart */}
      <Card>
        <CardHeader>
          <CardTitle>Revenue vs Expenses</CardTitle>
          <CardDescription>Monthly financial performance comparison</CardDescription>
        </CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={400}>
            <AreaChart data={financialData.monthlyData}>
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

      {/* Expense Breakdown */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Expense Categories</CardTitle>
            <CardDescription>Breakdown of operational expenses</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {financialData.expenseBreakdown.map((expense, index) => (
                <div key={index} className="flex items-center justify-between">
                  <div className="flex items-center space-x-3">
                    <div 
                      className="w-4 h-4 rounded-full" 
                      style={{ backgroundColor: expense.color }}
                    />
                    <span className="text-sm font-medium">{expense.category}</span>
                  </div>
                  <div className="text-right">
                    <div className="text-sm font-medium">{formatCurrency(expense.amount)}</div>
                    <div className="text-xs text-muted-foreground">{expense.percentage}%</div>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Revenue Breakdown</CardTitle>
            <CardDescription>Monthly revenue composition</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={financialData.monthlyData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="month" />
                <YAxis />
                <Tooltip formatter={(value) => formatCurrency(value)} />
                <Legend />
                <Bar dataKey="rent" stackId="a" fill="#3B82F6" name="Rent" />
                <Bar dataKey="utilities" stackId="a" fill="#10B981" name="Utilities" />
                <Bar dataKey="other" stackId="a" fill="#F59E0B" name="Other" />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Financial Ratios */}
      <Card>
        <CardHeader>
          <CardTitle>Key Financial Ratios</CardTitle>
          <CardDescription>Important financial performance indicators</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="text-center p-4 border rounded-lg">
              <div className="text-2xl font-bold text-green-600">{financialData.summary.roi}%</div>
              <div className="text-sm text-muted-foreground">Return on Investment</div>
            </div>
            <div className="text-center p-4 border rounded-lg">
              <div className="text-2xl font-bold text-blue-600">{formatCurrency(financialData.summary.cashFlow)}</div>
              <div className="text-sm text-muted-foreground">Operating Cash Flow</div>
            </div>
            <div className="text-center p-4 border rounded-lg">
              <div className="text-2xl font-bold text-purple-600">{financialData.summary.profitMargin}%</div>
              <div className="text-sm text-muted-foreground">Net Profit Margin</div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

