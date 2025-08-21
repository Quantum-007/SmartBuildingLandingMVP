import React, { useState, useEffect, useMemo } from 'react';
import { LineChart, Line, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, PieChart, Pie, Cell, ScatterChart, Scatter } from 'recharts';
import { Building, TrendingUp, DollarSign, Users, Zap, Shield, Activity, Target, Globe, Award, Crown, Sparkles, ArrowUpRight, ArrowDownRight, Calendar, Filter, Download, RefreshCw, Bell, Settings, ChevronRight, MapPin, Clock, AlertTriangle, CheckCircle, Star } from 'lucide-react';
import BuildingVisualization from '../3d/BuildingVisualization';
import PredictiveAnalytics from '../ai/PredictiveAnalytics';

// Premium Metric Card Component
function PremiumMetricCard({ title, value, change, changeType, icon: Icon, trend, subtitle, className = "" }) {
  return (
    <div className={`bg-white rounded-2xl shadow-lg border border-gray-100 p-6 hover:shadow-xl transition-all duration-300 hover:scale-[1.02] ${className}`}>
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className="p-3 rounded-xl bg-gradient-to-br from-blue-50 to-purple-50">
            <Icon className="w-6 h-6 text-blue-600" />
          </div>
          <div>
            <h3 className="font-medium text-gray-600 text-sm">{title}</h3>
            {subtitle && <p className="text-xs text-gray-400 mt-1">{subtitle}</p>}
          </div>
        </div>
        <div className={`flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium ${
          changeType === 'positive' ? 'bg-green-100 text-green-700' :
          changeType === 'negative' ? 'bg-red-100 text-red-700' :
          'bg-gray-100 text-gray-700'
        }`}>
          {changeType === 'positive' ? <ArrowUpRight className="w-3 h-3" /> : 
           changeType === 'negative' ? <ArrowDownRight className="w-3 h-3" /> : null}
          {change}
        </div>
      </div>
      
      <div className="space-y-2">
        <div className="text-3xl font-bold text-gray-900">{value}</div>
        {trend && (
          <div className="h-12">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trend}>
                <Line 
                  type="monotone" 
                  dataKey="value" 
                  stroke={changeType === 'positive' ? '#10b981' : changeType === 'negative' ? '#ef4444' : '#6b7280'} 
                  strokeWidth={2}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </div>
  );
}

// Portfolio Overview Component
function PortfolioOverview() {
  const [timeRange, setTimeRange] = useState('30D');
  const [selectedBuilding, setSelectedBuilding] = useState('all');

  const portfolioMetrics = {
    totalRevenue: { value: '$2,938,884', change: '+12.5%', changeType: 'positive' },
    netIncome: { value: '$1,969,893', change: '+18.7%', changeType: 'positive' },
    occupancyRate: { value: '93.4%', change: '+2.1%', changeType: 'positive' },
    avgRentSqFt: { value: '$46', change: '+5.8%', changeType: 'positive' },
    portfolioValue: { value: '$127.5M', change: '+8.2%', changeType: 'positive' },
    capRate: { value: '6.8%', change: '+0.3%', changeType: 'positive' },
    noi: { value: '$8.7M', change: '+15.2%', changeType: 'positive' },
    totalUnits: { value: '1,247', change: '+24', changeType: 'positive' }
  };

  const buildingPerformance = [
    { name: 'Tower A', revenue: 1200000, occupancy: 95, noi: 850000, capRate: 7.2, units: 200, location: 'Manhattan', type: 'Commercial' },
    { name: 'Tower B', revenue: 980000, occupancy: 88, noi: 720000, capRate: 6.8, units: 180, location: 'Brooklyn', type: 'Residential' },
    { name: 'Plaza Complex', revenue: 758884, occupancy: 92, noi: 520000, capRate: 6.5, units: 867, location: 'Queens', type: 'Mixed-Use' }
  ];

  const revenueData = [
    { month: 'Jan', revenue: 2800000, expenses: 1600000, noi: 1200000 },
    { month: 'Feb', revenue: 2850000, expenses: 1620000, noi: 1230000 },
    { month: 'Mar', revenue: 2900000, expenses: 1580000, noi: 1320000 },
    { month: 'Apr', revenue: 2950000, expenses: 1640000, noi: 1310000 },
    { month: 'May', revenue: 3000000, expenses: 1660000, noi: 1340000 },
    { month: 'Jun', revenue: 2938884, expenses: 1650000, noi: 1288884 }
  ];

  return (
    <div className="space-y-8">
      {/* Header with Controls */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 flex items-center gap-3">
            <Crown className="w-8 h-8 text-yellow-500" />
            Executive Portfolio Overview
          </h1>
          <p className="text-gray-600 mt-1">Real-time performance metrics and analytics</p>
        </div>
        
        <div className="flex items-center gap-3">
          <select 
            value={selectedBuilding}
            onChange={(e) => setSelectedBuilding(e.target.value)}
            className="px-4 py-2 border border-gray-200 rounded-lg bg-white text-sm font-medium"
          >
            <option value="all">All Properties</option>
            <option value="tower-a">Tower A</option>
            <option value="tower-b">Tower B</option>
            <option value="plaza">Plaza Complex</option>
          </select>
          
          <div className="flex items-center bg-gray-100 rounded-lg p-1">
            {['7D', '30D', '90D', '1Y'].map((range) => (
              <button
                key={range}
                onClick={() => setTimeRange(range)}
                className={`px-3 py-1 rounded-md text-sm font-medium transition-colors ${
                  timeRange === range 
                    ? 'bg-white text-blue-600 shadow-sm' 
                    : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                {range}
              </button>
            ))}
          </div>
          
          <button className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors">
            <Download className="w-4 h-4" />
            Export
          </button>
        </div>
      </div>

      {/* Key Metrics Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <PremiumMetricCard
          title="Total Revenue"
          subtitle="Monthly recurring revenue"
          value={portfolioMetrics.totalRevenue.value}
          change={portfolioMetrics.totalRevenue.change}
          changeType={portfolioMetrics.totalRevenue.changeType}
          icon={DollarSign}
          trend={revenueData.map(d => ({ value: d.revenue / 1000000 }))}
        />
        
        <PremiumMetricCard
          title="Net Operating Income"
          subtitle="After operating expenses"
          value={portfolioMetrics.noi.value}
          change={portfolioMetrics.noi.change}
          changeType={portfolioMetrics.noi.changeType}
          icon={TrendingUp}
          trend={revenueData.map(d => ({ value: d.noi / 1000000 }))}
        />
        
        <PremiumMetricCard
          title="Portfolio Occupancy"
          subtitle="Across all properties"
          value={portfolioMetrics.occupancyRate.value}
          change={portfolioMetrics.occupancyRate.change}
          changeType={portfolioMetrics.occupancyRate.changeType}
          icon={Users}
        />
        
        <PremiumMetricCard
          title="Portfolio Value"
          subtitle="Current market valuation"
          value={portfolioMetrics.portfolioValue.value}
          change={portfolioMetrics.portfolioValue.change}
          changeType={portfolioMetrics.portfolioValue.changeType}
          icon={Award}
        />
      </div>

      {/* Revenue Analytics Chart */}
      <div className="bg-white rounded-2xl shadow-lg border border-gray-100 p-8">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h3 className="text-xl font-semibold text-gray-900">Revenue & Profitability Analysis</h3>
            <p className="text-gray-600 text-sm mt-1">Monthly performance with predictive trends</p>
          </div>
          <div className="flex items-center gap-2">
            <div className="flex items-center gap-2 text-sm">
              <div className="w-3 h-3 bg-blue-500 rounded-full"></div>
              <span>Revenue</span>
            </div>
            <div className="flex items-center gap-2 text-sm">
              <div className="w-3 h-3 bg-green-500 rounded-full"></div>
              <span>NOI</span>
            </div>
            <div className="flex items-center gap-2 text-sm">
              <div className="w-3 h-3 bg-red-500 rounded-full"></div>
              <span>Expenses</span>
            </div>
          </div>
        </div>
        
        <div className="h-96">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={revenueData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="month" stroke="#6b7280" fontSize={12} />
              <YAxis stroke="#6b7280" fontSize={12} tickFormatter={(value) => `$${(value / 1000000).toFixed(1)}M`} />
              <Tooltip 
                contentStyle={{ 
                  backgroundColor: 'white', 
                  border: '1px solid #e5e7eb', 
                  borderRadius: '12px',
                  boxShadow: '0 10px 25px -5px rgba(0, 0, 0, 0.1)'
                }}
                formatter={(value) => [`$${(value / 1000000).toFixed(2)}M`, '']}
              />
              <Area
                type="monotone"
                dataKey="revenue"
                stackId="1"
                stroke="#3b82f6"
                fill="url(#revenueGradient)"
                strokeWidth={2}
              />
              <Area
                type="monotone"
                dataKey="noi"
                stackId="2"
                stroke="#10b981"
                fill="url(#noiGradient)"
                strokeWidth={2}
              />
              <defs>
                <linearGradient id="revenueGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3}/>
                  <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.1}/>
                </linearGradient>
                <linearGradient id="noiGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10b981" stopOpacity={0.3}/>
                  <stop offset="95%" stopColor="#10b981" stopOpacity={0.1}/>
                </linearGradient>
              </defs>
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Building Performance Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {buildingPerformance.map((building, index) => (
          <div key={building.name} className="bg-white rounded-2xl shadow-lg border border-gray-100 p-6 hover:shadow-xl transition-all duration-300">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h4 className="font-semibold text-gray-900 text-lg">{building.name}</h4>
                <div className="flex items-center gap-2 text-sm text-gray-600 mt-1">
                  <MapPin className="w-3 h-3" />
                  {building.location}
                  <span className="px-2 py-1 bg-blue-100 text-blue-700 rounded-full text-xs">
                    {building.type}
                  </span>
                </div>
              </div>
              <div className="text-right">
                <div className="text-2xl font-bold text-gray-900">
                  ${(building.revenue / 1000000).toFixed(1)}M
                </div>
                <div className="text-sm text-gray-600">Monthly Revenue</div>
              </div>
            </div>
            
            <div className="space-y-3">
              <div className="flex justify-between items-center">
                <span className="text-sm text-gray-600">Occupancy Rate</span>
                <span className="font-medium text-gray-900">{building.occupancy}%</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div 
                  className="bg-gradient-to-r from-green-400 to-green-600 h-2 rounded-full transition-all duration-300"
                  style={{ width: `${building.occupancy}%` }}
                ></div>
              </div>
              
              <div className="grid grid-cols-2 gap-4 pt-2">
                <div>
                  <div className="text-sm text-gray-600">Cap Rate</div>
                  <div className="font-semibold text-gray-900">{building.capRate}%</div>
                </div>
                <div>
                  <div className="text-sm text-gray-600">Units</div>
                  <div className="font-semibold text-gray-900">{building.units}</div>
                </div>
              </div>
            </div>
            
            <button className="w-full mt-4 flex items-center justify-center gap-2 px-4 py-2 bg-gray-50 hover:bg-gray-100 rounded-lg transition-colors text-sm font-medium text-gray-700">
              View Details
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}

// Market Intelligence Component
function MarketIntelligence() {
  const marketData = {
    marketTrends: [
      { metric: 'Average Rent Growth', value: '+4.2%', trend: 'up', benchmark: '3.8%' },
      { metric: 'Vacancy Rate', value: '6.8%', trend: 'down', benchmark: '8.1%' },
      { metric: 'Cap Rate Compression', value: '-0.3%', trend: 'down', benchmark: '-0.1%' },
      { metric: 'Construction Costs', value: '+12.5%', trend: 'up', benchmark: '+8.9%' }
    ],
    competitorAnalysis: [
      { name: 'Premium Properties Inc', occupancy: 91, avgRent: 42, marketShare: 15 },
      { name: 'Metropolitan Holdings', occupancy: 87, avgRent: 45, marketShare: 22 },
      { name: 'QuantumEstate (You)', occupancy: 93, avgRent: 46, marketShare: 18 },
      { name: 'Urban Development Co', occupancy: 89, avgRent: 41, marketShare: 12 }
    ]
  };

  return (
    <div className="space-y-6">
      <div className="bg-gradient-to-r from-indigo-600 to-purple-600 rounded-2xl p-6 text-white">
        <div className="flex items-center gap-3 mb-2">
          <Globe className="w-6 h-6" />
          <h3 className="text-xl font-semibold">Market Intelligence</h3>
        </div>
        <p className="text-indigo-100">Real-time market analysis and competitive positioning</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Market Trends */}
        <div className="bg-white rounded-2xl shadow-lg border border-gray-100 p-6">
          <h4 className="font-semibold text-gray-900 mb-4">Market Trends</h4>
          <div className="space-y-4">
            {marketData.marketTrends.map((trend, index) => (
              <div key={index} className="flex items-center justify-between p-3 rounded-lg bg-gray-50">
                <div>
                  <div className="font-medium text-gray-900">{trend.metric}</div>
                  <div className="text-sm text-gray-600">Benchmark: {trend.benchmark}</div>
                </div>
                <div className="text-right">
                  <div className={`text-lg font-bold ${
                    trend.trend === 'up' ? 'text-green-600' : 'text-red-600'
                  }`}>
                    {trend.value}
                  </div>
                  <div className="flex items-center gap-1">
                    {trend.trend === 'up' ? 
                      <ArrowUpRight className="w-4 h-4 text-green-600" /> :
                      <ArrowDownRight className="w-4 h-4 text-red-600" />
                    }
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Competitive Analysis */}
        <div className="bg-white rounded-2xl shadow-lg border border-gray-100 p-6">
          <h4 className="font-semibold text-gray-900 mb-4">Competitive Analysis</h4>
          <div className="space-y-3">
            {marketData.competitorAnalysis.map((competitor, index) => (
              <div key={index} className={`p-3 rounded-lg ${
                competitor.name.includes('QuantumEstate') 
                  ? 'bg-blue-50 border border-blue-200' 
                  : 'bg-gray-50'
              }`}>
                <div className="flex items-center justify-between mb-2">
                  <div className="font-medium text-gray-900 flex items-center gap-2">
                    {competitor.name}
                    {competitor.name.includes('QuantumEstate') && (
                      <Star className="w-4 h-4 text-yellow-500 fill-current" />
                    )}
                  </div>
                  <div className="text-sm text-gray-600">{competitor.marketShare}% market share</div>
                </div>
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <span className="text-gray-600">Occupancy: </span>
                    <span className="font-medium">{competitor.occupancy}%</span>
                  </div>
                  <div>
                    <span className="text-gray-600">Avg Rent: </span>
                    <span className="font-medium">${competitor.avgRent}/sqft</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

// ESG & Sustainability Component
function ESGDashboard() {
  const esgMetrics = {
    energyEfficiency: 92.5,
    carbonReduction: 34.2,
    waterConservation: 28.7,
    wasteReduction: 45.3,
    greenCertifications: 8,
    tenantSatisfaction: 4.6
  };

  const sustainabilityData = [
    { month: 'Jan', energy: 85, carbon: 30, water: 25, waste: 40 },
    { month: 'Feb', energy: 87, carbon: 32, water: 26, waste: 42 },
    { month: 'Mar', energy: 89, carbon: 33, water: 27, waste: 43 },
    { month: 'Apr', energy: 90, carbon: 34, water: 28, waste: 44 },
    { month: 'May', energy: 91, carbon: 34, water: 28, waste: 45 },
    { month: 'Jun', energy: 92.5, carbon: 34.2, water: 28.7, waste: 45.3 }
  ];

  return (
    <div className="space-y-6">
      <div className="bg-gradient-to-r from-green-600 to-emerald-600 rounded-2xl p-6 text-white">
        <div className="flex items-center gap-3 mb-2">
          <Sparkles className="w-6 h-6" />
          <h3 className="text-xl font-semibold">ESG & Sustainability</h3>
        </div>
        <p className="text-green-100">Environmental, Social, and Governance performance metrics</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        <div className="bg-white rounded-2xl shadow-lg border border-gray-100 p-6">
          <div className="flex items-center gap-3 mb-4">
            <div className="p-2 rounded-lg bg-green-100">
              <Zap className="w-5 h-5 text-green-600" />
            </div>
            <div>
              <h4 className="font-semibold text-gray-900">Energy Efficiency</h4>
              <p className="text-sm text-gray-600">ENERGY STAR Score</p>
            </div>
          </div>
          <div className="text-3xl font-bold text-green-600 mb-2">{esgMetrics.energyEfficiency}</div>
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div 
              className="bg-gradient-to-r from-green-400 to-green-600 h-2 rounded-full"
              style={{ width: `${esgMetrics.energyEfficiency}%` }}
            ></div>
          </div>
        </div>

        <div className="bg-white rounded-2xl shadow-lg border border-gray-100 p-6">
          <div className="flex items-center gap-3 mb-4">
            <div className="p-2 rounded-lg bg-blue-100">
              <Activity className="w-5 h-5 text-blue-600" />
            </div>
            <div>
              <h4 className="font-semibold text-gray-900">Carbon Reduction</h4>
              <p className="text-sm text-gray-600">vs. Baseline Year</p>
            </div>
          </div>
          <div className="text-3xl font-bold text-blue-600 mb-2">{esgMetrics.carbonReduction}%</div>
          <div className="text-sm text-gray-600">Target: 50% by 2030</div>
        </div>

        <div className="bg-white rounded-2xl shadow-lg border border-gray-100 p-6">
          <div className="flex items-center gap-3 mb-4">
            <div className="p-2 rounded-lg bg-purple-100">
              <Award className="w-5 h-5 text-purple-600" />
            </div>
            <div>
              <h4 className="font-semibold text-gray-900">Green Certifications</h4>
              <p className="text-sm text-gray-600">LEED, BREEAM, WELL</p>
            </div>
          </div>
          <div className="text-3xl font-bold text-purple-600 mb-2">{esgMetrics.greenCertifications}</div>
          <div className="text-sm text-gray-600">Across portfolio</div>
        </div>
      </div>

      <div className="bg-white rounded-2xl shadow-lg border border-gray-100 p-6">
        <h4 className="font-semibold text-gray-900 mb-4">Sustainability Performance Trends</h4>
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={sustainabilityData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="month" stroke="#6b7280" fontSize={12} />
              <YAxis stroke="#6b7280" fontSize={12} />
              <Tooltip />
              <Line type="monotone" dataKey="energy" stroke="#10b981" strokeWidth={2} name="Energy Efficiency" />
              <Line type="monotone" dataKey="carbon" stroke="#3b82f6" strokeWidth={2} name="Carbon Reduction" />
              <Line type="monotone" dataKey="water" stroke="#8b5cf6" strokeWidth={2} name="Water Conservation" />
              <Line type="monotone" dataKey="waste" stroke="#f59e0b" strokeWidth={2} name="Waste Reduction" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}

// Main Billionaire Owner Dashboard
export default function BillionaireOwnerDashboard({ className = "" }) {
  const [activeTab, setActiveTab] = useState('overview');
  const [notifications, setNotifications] = useState([
    { id: 1, type: 'success', message: 'Tower A achieved 95% occupancy milestone', time: '2 hours ago' },
    { id: 2, type: 'warning', message: 'Energy costs increased 3% this month', time: '4 hours ago' },
    { id: 3, type: 'info', message: 'New lease signed for Plaza Complex', time: '1 day ago' }
  ]);

  const tabs = [
    { id: 'overview', label: 'Portfolio Overview', icon: Crown },
    { id: '3d', label: '3D Building Sim', icon: Building },
    { id: 'ai', label: 'AI Analytics', icon: Activity },
    { id: 'market', label: 'Market Intel', icon: Globe },
    { id: 'esg', label: 'ESG & Sustainability', icon: Sparkles }
  ];

  return (
    <div className={`min-h-screen bg-gradient-to-br from-gray-50 via-blue-50 to-purple-50 ${className}`}>
      {/* Premium Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-xl bg-gradient-to-br from-blue-600 to-purple-600">
                <Building className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900">QuantumEstate</h1>
                <p className="text-sm text-gray-600">Executive Dashboard</p>
              </div>
            </div>
          </div>
          
          <div className="flex items-center gap-4">
            <button className="relative p-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors">
              <Bell className="w-5 h-5" />
              {notifications.length > 0 && (
                <span className="absolute -top-1 -right-1 w-3 h-3 bg-red-500 rounded-full"></span>
              )}
            </button>
            <button className="p-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors">
              <Settings className="w-5 h-5" />
            </button>
            <div className="flex items-center gap-3 pl-4 border-l border-gray-200">
              <div className="w-8 h-8 bg-gradient-to-br from-blue-600 to-purple-600 rounded-full flex items-center justify-center text-white font-semibold text-sm">
                O
              </div>
              <div>
                <div className="font-medium text-gray-900">Owner</div>
                <div className="text-xs text-gray-600">Executive Access</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="bg-white border-b border-gray-200 px-6">
        <div className="flex space-x-8">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-1 py-4 border-b-2 font-medium text-sm transition-colors ${
                activeTab === tab.id
                  ? 'border-blue-600 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              <tab.icon className="w-4 h-4" />
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Content Area */}
      <div className="p-6">
        {activeTab === 'overview' && <PortfolioOverview />}
        {activeTab === '3d' && (
          <div className="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden">
            <div className="p-6 border-b border-gray-200">
              <h3 className="text-xl font-semibold text-gray-900">3D Building Simulation</h3>
              <p className="text-gray-600 text-sm mt-1">Interactive real-time building visualization and control</p>
            </div>
            <div className="h-[600px]">
              <BuildingVisualization />
            </div>
          </div>
        )}
        {activeTab === 'ai' && <PredictiveAnalytics />}
        {activeTab === 'market' && <MarketIntelligence />}
        {activeTab === 'esg' && <ESGDashboard />}
      </div>
    </div>
  );
}

