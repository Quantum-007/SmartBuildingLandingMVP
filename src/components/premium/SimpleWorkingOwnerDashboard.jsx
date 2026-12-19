import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { LineChart, Line, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { 
  Building, TrendingUp, DollarSign, Users, Zap, 
  Crown, ArrowUpRight, Settings, Bell
} from 'lucide-react';
import MuJoCoQualityBuildingSimulation from '../3d/MuJoCoQualityBuildingSimulation';
import { 
  ROICalculator, 
  ValuePropositionCard, 
  CompetitiveAdvantage, 
  ImplementationTimeline,
  SuccessMetrics 
} from '../ui/value-demonstration';

// Simple Real-time Data Hook
function useRealTimeData() {
  const [data, setData] = useState({
    revenue: 2938884,
    noi: 8700000,
    occupancy: 93.4,
    portfolioValue: 127500000
  });

  useEffect(() => {
    const interval = setInterval(() => {
      setData(prev => ({
        ...prev,
        revenue: prev.revenue + Math.floor(Math.random() * 1000 - 500),
        occupancy: Math.max(85, Math.min(100, prev.occupancy + (Math.random() - 0.5) * 0.5))
      }));
    }, 5000);

    return () => clearInterval(interval);
  }, []);

  return data;
}

// Simple Metric Card Component
function MetricCard({ title, value, change, icon: Icon, color }) {
  const formatValue = (val) => {
    if (val >= 1000000) {
      return `$${(val / 1000000).toFixed(1)}M`;
    } else if (val >= 1000) {
      return `$${(val / 1000).toFixed(1)}K`;
    }
    return `$${val.toFixed(1)}`;
  };

  return (
    <div className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm hover:shadow-md transition-shadow">
      <div className="flex items-center justify-between mb-4">
        <div className={`p-3 rounded-lg ${color} bg-opacity-10`}>
          <Icon className={`w-6 h-6 ${color.replace('bg-', 'text-')}`} />
        </div>
        <div className="flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium bg-green-100 text-green-700">
          <ArrowUpRight className="w-3 h-3" />
          {change}%
        </div>
      </div>
      
      <div className="space-y-1">
        <h3 className="text-sm font-medium text-gray-600">{title}</h3>
        <div className="text-2xl font-bold text-gray-900">
          {typeof value === 'string' ? value : formatValue(value)}
        </div>
      </div>
    </div>
  );
}

// Simple Chart Component
function SimpleChart({ data, title }) {
  return (
    <div className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm">
      <h3 className="text-lg font-semibold text-gray-900 mb-4">{title}</h3>
      <div style={{ height: 300 }}>
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data}>
            <defs>
              <linearGradient id="colorRevenue" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3}/>
                <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
            <XAxis dataKey="month" stroke="#6b7280" fontSize={12} />
            <YAxis stroke="#6b7280" fontSize={12} />
            <Tooltip 
              contentStyle={{ 
                backgroundColor: 'white', 
                border: '1px solid #e5e7eb', 
                borderRadius: '8px'
              }}
            />
            <Area 
              type="monotone" 
              dataKey="value" 
              stroke="#3b82f6" 
              strokeWidth={2}
              fillOpacity={1} 
              fill="url(#colorRevenue)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

// Main Simple Owner Dashboard Component
export default function SimpleWorkingOwnerDashboard({ className = "" }) {
  const realTimeData = useRealTimeData();

  // Sample data for charts
  const revenueData = [
    { month: 'Jan', value: 2800000 },
    { month: 'Feb', value: 2850000 },
    { month: 'Mar', value: 2920000 },
    { month: 'Apr', value: 2880000 },
    { month: 'May', value: 2950000 },
    { month: 'Jun', value: 2938884 }
  ];

  return (
    <div className={`min-h-screen bg-gray-50 ${className}`}>
      {/* Header */}
      <div className="bg-white border-b border-gray-200">
        <div className="px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-xl bg-gradient-to-br from-blue-600 to-purple-600">
                  <Building className="w-6 h-6 text-white" />
                </div>
                <div>
                  <h1 className="text-xl font-bold text-gray-900">QuantumEstate</h1>
                  <p className="text-sm text-gray-600">Owner Dashboard</p>
                </div>
              </div>
              
              <div className="flex items-center gap-2 px-3 py-1 bg-green-100 rounded-full">
                <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                <span className="text-green-700 text-sm font-medium">Live Data</span>
              </div>
            </div>
            
            <div className="flex items-center gap-4">
              <Link to="/owner/microgrid" className="hidden md:inline-flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium text-emerald-700 bg-emerald-50 hover:bg-emerald-100">
                <Zap className="w-4 h-4" />
                Maryland Microgrid
              </Link>
              <button className="p-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors">
                <Bell className="w-5 h-5" />
              </button>
              <button className="p-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors">
                <Settings className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="p-6 space-y-6">
        {/* Metrics Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <MetricCard
            title="Monthly Revenue"
            value={realTimeData.revenue}
            change={12.5}
            icon={DollarSign}
            color="bg-green-500"
          />
          <MetricCard
            title="Net Operating Income"
            value={realTimeData.noi}
            change={15.2}
            icon={TrendingUp}
            color="bg-blue-500"
          />
          <MetricCard
            title="Portfolio Occupancy"
            value={`${realTimeData.occupancy.toFixed(1)}%`}
            change={2.1}
            icon={Users}
            color="bg-purple-500"
          />
          <MetricCard
            title="Portfolio Value"
            value={realTimeData.portfolioValue}
            change={8.2}
            icon={Crown}
            color="bg-amber-500"
          />
        </div>

        {/* Charts Section */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <SimpleChart
            data={revenueData}
            title="Revenue Trend"
          />
          
          <div className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm">
            <h3 className="text-lg font-semibold text-gray-900 mb-6">Key Performance Indicators</h3>
            <div className="space-y-6">
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-gray-700">Occupancy Rate</span>
                  <span className="text-sm font-bold text-blue-600">{realTimeData.occupancy.toFixed(1)}%</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div 
                    className="bg-blue-600 h-2 rounded-full transition-all duration-500"
                    style={{ width: `${realTimeData.occupancy}%` }}
                  ></div>
                </div>
              </div>
              
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-gray-700">Energy Efficiency</span>
                  <span className="text-sm font-bold text-green-600">94.2%</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div 
                    className="bg-green-600 h-2 rounded-full"
                    style={{ width: '94.2%' }}
                  ></div>
                </div>
              </div>
              
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-gray-700">Tenant Satisfaction</span>
                  <span className="text-sm font-bold text-purple-600">96.8%</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div 
                    className="bg-purple-600 h-2 rounded-full"
                    style={{ width: '96.8%' }}
                  ></div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* 3D Building Simulation */}
        <div className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Live Building Simulation</h3>
          <p className="text-gray-600 mb-4">Real-time 3D visualization of building operations, environmental sensors, and robot fleet management</p>
          <MuJoCoQualityBuildingSimulation 
            className="w-full"
            buildingData={{
              floors: 25,
              totalArea: 450000,
              occupancyRate: realTimeData.occupancy
            }}
            onFloorSelect={(floor) => console.log('Selected floor:', floor)}
            onRobotSelect={(robot) => console.log('Selected robot:', robot)}
          />
        </div>

        {/* Value Demonstration Section */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <ROICalculator />
          <SuccessMetrics />
        </div>

        {/* Value Proposition Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <ValuePropositionCard
            icon={Zap}
            title="Energy Optimization"
            description="AI-powered energy management"
            color="amber"
            metrics={[
              { label: "Cost Reduction", value: "34.5%", trend: true },
              { label: "Carbon Footprint", value: "-28%", trend: true },
              { label: "Peak Load Reduction", value: "22%", trend: true }
            ]}
          />
          <ValuePropositionCard
            icon={Users}
            title="Tenant Experience"
            description="Enhanced comfort and satisfaction"
            color="blue"
            metrics={[
              { label: "Satisfaction Score", value: "96.8%", trend: true },
              { label: "Response Time", value: "< 2min", trend: true },
              { label: "Retention Rate", value: "94.2%", trend: true }
            ]}
          />
          <ValuePropositionCard
            icon={TrendingUp}
            title="Operational Efficiency"
            description="Streamlined building operations"
            color="green"
            metrics={[
              { label: "Maintenance Costs", value: "-42%", trend: true },
              { label: "System Uptime", value: "99.7%", trend: true },
              { label: "Staff Productivity", value: "+35%", trend: true }
            ]}
          />
          <ValuePropositionCard
            icon={Crown}
            title="Asset Value"
            description="Increased property valuation"
            color="purple"
            metrics={[
              { label: "Property Value", value: "+15.2%", trend: true },
              { label: "NOI Growth", value: "+18.5%", trend: true },
              { label: "Market Premium", value: "12%", trend: true }
            ]}
          />
        </div>

        {/* Competitive Advantage and Implementation */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <CompetitiveAdvantage />
          <ImplementationTimeline />
        </div>

        {/* Quick Actions */}
        <div className="bg-gradient-to-r from-blue-600 to-purple-600 rounded-xl p-6 text-white">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-xl font-bold mb-2">Portfolio Performance</h3>
              <p className="text-blue-100">Your properties are performing exceptionally well with strong occupancy and revenue growth.</p>
            </div>
            <div className="text-right">
              <div className="text-3xl font-bold">${(realTimeData.portfolioValue / 1000000).toFixed(1)}M</div>
              <div className="text-blue-200">Total Portfolio Value</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

