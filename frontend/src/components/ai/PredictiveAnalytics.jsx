import React, { useState, useEffect, useMemo } from 'react';
import { LineChart, Line, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ScatterChart, Scatter, Cell, PieChart, Pie } from 'recharts';
import { Brain, TrendingUp, AlertTriangle, Zap, Users, DollarSign, Activity, Target, Cpu, BarChart3 } from 'lucide-react';

// AI Prediction Engine Simulation
class PredictionEngine {
  static generateEnergyPrediction(historicalData, days = 30) {
    const predictions = [];
    const lastValue = historicalData[historicalData.length - 1]?.value || 100;
    
    for (let i = 1; i <= days; i++) {
      const trend = Math.sin(i * 0.1) * 10; // Seasonal pattern
      const randomVariation = (Math.random() - 0.5) * 20;
      const efficiency = Math.max(0.8, 1 - (i * 0.002)); // Gradual efficiency improvement
      
      const predictedValue = Math.max(0, lastValue + trend + randomVariation * efficiency);
      
      predictions.push({
        date: new Date(Date.now() + i * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
        predicted: Math.round(predictedValue),
        confidence: Math.max(60, 95 - i * 1.2), // Decreasing confidence over time
        savings: Math.round(Math.max(0, (lastValue - predictedValue) * 0.15))
      });
    }
    
    return predictions;
  }

  static generateOccupancyPrediction(historicalData, hours = 168) { // 1 week
    const predictions = [];
    const now = new Date();
    
    for (let i = 1; i <= hours; i++) {
      const hour = (now.getHours() + i) % 24;
      const dayOfWeek = Math.floor((now.getDay() + i / 24)) % 7;
      
      // Business hours pattern
      let baseOccupancy = 20; // Minimum occupancy
      if (dayOfWeek >= 1 && dayOfWeek <= 5) { // Weekdays
        if (hour >= 8 && hour <= 18) {
          baseOccupancy = 70 + Math.sin((hour - 8) * Math.PI / 10) * 25;
        }
      } else { // Weekends
        if (hour >= 10 && hour <= 16) {
          baseOccupancy = 30 + Math.sin((hour - 10) * Math.PI / 6) * 15;
        }
      }
      
      const variation = (Math.random() - 0.5) * 20;
      const occupancy = Math.max(0, Math.min(100, baseOccupancy + variation));
      
      predictions.push({
        time: new Date(now.getTime() + i * 60 * 60 * 1000).toISOString(),
        occupancy: Math.round(occupancy),
        confidence: Math.random() * 20 + 75,
        peakProbability: occupancy > 80 ? Math.random() * 40 + 60 : Math.random() * 30
      });
    }
    
    return predictions;
  }

  static generateMaintenancePrediction(equipmentData) {
    return equipmentData.map(equipment => {
      const age = equipment.age || Math.random() * 10;
      const usage = equipment.usage || Math.random() * 100;
      const lastMaintenance = equipment.lastMaintenance || Math.random() * 365;
      
      // AI risk calculation
      const ageRisk = Math.min(100, age * 8);
      const usageRisk = usage * 0.6;
      const maintenanceRisk = Math.min(100, lastMaintenance * 0.3);
      
      const overallRisk = (ageRisk + usageRisk + maintenanceRisk) / 3;
      const daysUntilMaintenance = Math.max(1, 365 - (overallRisk * 3.65));
      
      return {
        ...equipment,
        riskScore: Math.round(overallRisk),
        predictedFailureDate: new Date(Date.now() + daysUntilMaintenance * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
        recommendedAction: overallRisk > 70 ? 'Immediate' : overallRisk > 40 ? 'Schedule Soon' : 'Monitor',
        costImpact: Math.round(overallRisk * 100 + Math.random() * 5000),
        confidence: Math.round(85 + Math.random() * 10)
      };
    });
  }

  static generateFinancialForecast(currentMetrics, months = 12) {
    const forecast = [];
    const baseRevenue = currentMetrics.revenue || 2938884;
    const baseExpenses = currentMetrics.expenses || 1500000;
    
    for (let i = 1; i <= months; i++) {
      const seasonality = 1 + Math.sin((i - 1) * Math.PI / 6) * 0.1; // Seasonal variation
      const growth = Math.pow(1.02, i); // 2% monthly growth
      const marketVariation = 1 + (Math.random() - 0.5) * 0.1;
      
      const revenue = Math.round(baseRevenue * growth * seasonality * marketVariation);
      const expenses = Math.round(baseExpenses * Math.pow(1.015, i) * marketVariation);
      const profit = revenue - expenses;
      
      forecast.push({
        month: new Date(Date.now() + i * 30 * 24 * 60 * 60 * 1000).toLocaleDateString('en-US', { month: 'short', year: 'numeric' }),
        revenue,
        expenses,
        profit,
        profitMargin: Math.round((profit / revenue) * 100),
        confidence: Math.max(60, 95 - i * 2)
      });
    }
    
    return forecast;
  }
}

// AI Insights Component
function AIInsights({ predictions, type }) {
  const insights = useMemo(() => {
    switch (type) {
      case 'energy':
        const avgSavings = predictions.reduce((acc, p) => acc + (p.savings || 0), 0) / predictions.length;
        const totalSavings = predictions.reduce((acc, p) => acc + (p.savings || 0), 0);
        return [
          { icon: Zap, text: `Predicted ${avgSavings.toFixed(0)}% average energy savings`, impact: 'positive' },
          { icon: DollarSign, text: `Potential cost savings: $${(totalSavings * 0.12).toLocaleString()}`, impact: 'positive' },
          { icon: TrendingUp, text: 'Peak usage optimization opportunities identified', impact: 'neutral' }
        ];
      
      case 'occupancy':
        const peakHours = predictions.filter(p => p.occupancy > 80).length;
        const avgOccupancy = predictions.reduce((acc, p) => acc + p.occupancy, 0) / predictions.length;
        return [
          { icon: Users, text: `${peakHours} peak occupancy periods predicted`, impact: 'neutral' },
          { icon: Target, text: `${avgOccupancy.toFixed(0)}% average occupancy forecast`, impact: 'positive' },
          { icon: Activity, text: 'Space utilization optimization recommended', impact: 'positive' }
        ];
      
      case 'maintenance':
        const highRisk = predictions.filter(p => p.riskScore > 70).length;
        const totalCost = predictions.reduce((acc, p) => acc + (p.costImpact || 0), 0);
        return [
          { icon: AlertTriangle, text: `${highRisk} equipment items require immediate attention`, impact: 'negative' },
          { icon: DollarSign, text: `Preventive maintenance can save $${totalCost.toLocaleString()}`, impact: 'positive' },
          { icon: Brain, text: 'AI-optimized maintenance schedule generated', impact: 'positive' }
        ];
      
      default:
        return [];
    }
  }, [predictions, type]);

  return (
    <div className="space-y-3">
      <h4 className="font-semibold text-gray-900 flex items-center gap-2">
        <Brain className="w-4 h-4 text-purple-600" />
        AI Insights
      </h4>
      <div className="space-y-2">
        {insights.map((insight, index) => (
          <div key={index} className="flex items-start gap-3 p-3 rounded-lg bg-gray-50">
            <insight.icon className={`w-4 h-4 mt-0.5 ${
              insight.impact === 'positive' ? 'text-green-600' :
              insight.impact === 'negative' ? 'text-red-600' :
              'text-blue-600'
            }`} />
            <span className="text-sm text-gray-700">{insight.text}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

// Energy Prediction Chart
function EnergyPredictionChart({ data }) {
  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">Energy Consumption Forecast</h3>
          <p className="text-sm text-gray-600">AI-powered 30-day prediction with optimization recommendations</p>
        </div>
        <div className="flex items-center gap-2 px-3 py-1 bg-purple-100 text-purple-700 rounded-full text-sm">
          <Cpu className="w-4 h-4" />
          ML Model: 94% Accuracy
        </div>
      </div>
      
      <div className="h-80 mb-6">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
            <XAxis 
              dataKey="date" 
              stroke="#6b7280"
              fontSize={12}
              tickFormatter={(value) => new Date(value).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
            />
            <YAxis stroke="#6b7280" fontSize={12} />
            <Tooltip 
              contentStyle={{ 
                backgroundColor: 'white', 
                border: '1px solid #e5e7eb', 
                borderRadius: '8px',
                boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)'
              }}
              formatter={(value, name) => [
                name === 'predicted' ? `${value} kWh` : `$${value}`,
                name === 'predicted' ? 'Predicted Usage' : 'Potential Savings'
              ]}
            />
            <Area
              type="monotone"
              dataKey="predicted"
              stroke="#8b5cf6"
              fill="url(#energyGradient)"
              strokeWidth={2}
            />
            <Area
              type="monotone"
              dataKey="savings"
              stroke="#10b981"
              fill="url(#savingsGradient)"
              strokeWidth={2}
            />
            <defs>
              <linearGradient id="energyGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.3}/>
                <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0.1}/>
              </linearGradient>
              <linearGradient id="savingsGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#10b981" stopOpacity={0.3}/>
                <stop offset="95%" stopColor="#10b981" stopOpacity={0.1}/>
              </linearGradient>
            </defs>
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <AIInsights predictions={data} type="energy" />
    </div>
  );
}

// Occupancy Prediction Chart
function OccupancyPredictionChart({ data }) {
  const chartData = data.slice(0, 48); // Show 48 hours

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">Occupancy Forecast</h3>
          <p className="text-sm text-gray-600">48-hour prediction with peak period identification</p>
        </div>
        <div className="flex items-center gap-2 px-3 py-1 bg-blue-100 text-blue-700 rounded-full text-sm">
          <Activity className="w-4 h-4" />
          Real-time Learning
        </div>
      </div>
      
      <div className="h-80 mb-6">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
            <XAxis 
              dataKey="time" 
              stroke="#6b7280"
              fontSize={12}
              tickFormatter={(value) => new Date(value).toLocaleTimeString('en-US', { hour: 'numeric' })}
            />
            <YAxis stroke="#6b7280" fontSize={12} domain={[0, 100]} />
            <Tooltip 
              contentStyle={{ 
                backgroundColor: 'white', 
                border: '1px solid #e5e7eb', 
                borderRadius: '8px',
                boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)'
              }}
              formatter={(value, name) => [
                name === 'occupancy' ? `${value}%` : `${value}%`,
                name === 'occupancy' ? 'Predicted Occupancy' : 'Peak Probability'
              ]}
            />
            <Line
              type="monotone"
              dataKey="occupancy"
              stroke="#3b82f6"
              strokeWidth={3}
              dot={false}
            />
            <Line
              type="monotone"
              dataKey="peakProbability"
              stroke="#f59e0b"
              strokeWidth={2}
              strokeDasharray="5 5"
              dot={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <AIInsights predictions={data} type="occupancy" />
    </div>
  );
}

// Maintenance Prediction Component
function MaintenancePredictionChart({ data }) {
  const riskDistribution = [
    { name: 'Low Risk', value: data.filter(d => d.riskScore < 40).length, color: '#10b981' },
    { name: 'Medium Risk', value: data.filter(d => d.riskScore >= 40 && d.riskScore < 70).length, color: '#f59e0b' },
    { name: 'High Risk', value: data.filter(d => d.riskScore >= 70).length, color: '#ef4444' }
  ];

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">Predictive Maintenance</h3>
          <p className="text-sm text-gray-600">AI-driven equipment failure prediction and optimization</p>
        </div>
        <div className="flex items-center gap-2 px-3 py-1 bg-red-100 text-red-700 rounded-full text-sm">
          <AlertTriangle className="w-4 h-4" />
          {data.filter(d => d.riskScore >= 70).length} Critical
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        {/* Risk Distribution Pie Chart */}
        <div className="h-64">
          <h4 className="font-medium text-gray-900 mb-3">Risk Distribution</h4>
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={riskDistribution}
                cx="50%"
                cy="50%"
                innerRadius={40}
                outerRadius={80}
                dataKey="value"
              >
                {riskDistribution.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Equipment List */}
        <div className="space-y-3">
          <h4 className="font-medium text-gray-900">Critical Equipment</h4>
          <div className="space-y-2 max-h-48 overflow-y-auto">
            {data
              .sort((a, b) => b.riskScore - a.riskScore)
              .slice(0, 6)
              .map((equipment, index) => (
                <div key={index} className="flex items-center justify-between p-3 rounded-lg bg-gray-50">
                  <div>
                    <div className="font-medium text-sm text-gray-900">{equipment.name}</div>
                    <div className="text-xs text-gray-600">{equipment.location}</div>
                  </div>
                  <div className="text-right">
                    <div className={`text-sm font-medium ${
                      equipment.riskScore >= 70 ? 'text-red-600' :
                      equipment.riskScore >= 40 ? 'text-yellow-600' :
                      'text-green-600'
                    }`}>
                      {equipment.riskScore}% Risk
                    </div>
                    <div className="text-xs text-gray-500">{equipment.recommendedAction}</div>
                  </div>
                </div>
              ))}
          </div>
        </div>
      </div>

      <AIInsights predictions={data} type="maintenance" />
    </div>
  );
}

// Main Predictive Analytics Component
export default function PredictiveAnalytics({ className = "" }) {
  const [activeTab, setActiveTab] = useState('energy');
  const [predictions, setPredictions] = useState({
    energy: [],
    occupancy: [],
    maintenance: [],
    financial: []
  });

  useEffect(() => {
    // Simulate loading predictions
    const loadPredictions = async () => {
      // Mock historical data
      const historicalEnergy = Array.from({ length: 30 }, (_, i) => ({
        date: new Date(Date.now() - (30 - i) * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
        value: 100 + Math.sin(i * 0.2) * 20 + Math.random() * 10
      }));

      const mockEquipment = [
        { name: 'HVAC System A', location: 'Floor 15', age: 8, usage: 85, lastMaintenance: 180 },
        { name: 'Elevator Bank B', location: 'Central Core', age: 12, usage: 95, lastMaintenance: 90 },
        { name: 'Lighting System C', location: 'Floor 8', age: 5, usage: 70, lastMaintenance: 45 },
        { name: 'Fire Safety System', location: 'Building Wide', age: 15, usage: 30, lastMaintenance: 365 },
        { name: 'Security Cameras', location: 'Perimeter', age: 3, usage: 100, lastMaintenance: 120 },
        { name: 'Water Pumps', location: 'Basement', age: 10, usage: 60, lastMaintenance: 200 }
      ];

      setPredictions({
        energy: PredictionEngine.generateEnergyPrediction(historicalEnergy),
        occupancy: PredictionEngine.generateOccupancyPrediction([]),
        maintenance: PredictionEngine.generateMaintenancePrediction(mockEquipment),
        financial: PredictionEngine.generateFinancialForecast({ revenue: 2938884, expenses: 1500000 })
      });
    };

    loadPredictions();
  }, []);

  const tabs = [
    { id: 'energy', label: 'Energy Optimization', icon: Zap },
    { id: 'occupancy', label: 'Occupancy Forecast', icon: Users },
    { id: 'maintenance', label: 'Predictive Maintenance', icon: AlertTriangle },
    { id: 'financial', label: 'Financial Forecast', icon: DollarSign }
  ];

  return (
    <div className={`space-y-6 ${className}`}>
      {/* Header */}
      <div className="bg-gradient-to-r from-purple-600 to-blue-600 rounded-xl p-6 text-white">
        <div className="flex items-center gap-3 mb-2">
          <Brain className="w-8 h-8" />
          <h2 className="text-2xl font-bold">AI-Powered Predictive Analytics</h2>
        </div>
        <p className="text-purple-100">
          Advanced machine learning algorithms providing actionable insights for optimal building performance
        </p>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-colors ${
              activeTab === tab.id
                ? 'bg-purple-600 text-white'
                : 'bg-white text-gray-600 hover:bg-gray-50 border border-gray-200'
            }`}
          >
            <tab.icon className="w-4 h-4" />
            {tab.label}
          </button>
        ))}
      </div>

      {/* Content */}
      <div className="min-h-96">
        {activeTab === 'energy' && <EnergyPredictionChart data={predictions.energy} />}
        {activeTab === 'occupancy' && <OccupancyPredictionChart data={predictions.occupancy} />}
        {activeTab === 'maintenance' && <MaintenancePredictionChart data={predictions.maintenance} />}
        {activeTab === 'financial' && (
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Financial Forecast</h3>
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={predictions.financial}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                  <XAxis dataKey="month" stroke="#6b7280" fontSize={12} />
                  <YAxis stroke="#6b7280" fontSize={12} />
                  <Tooltip />
                  <Area
                    type="monotone"
                    dataKey="revenue"
                    stackId="1"
                    stroke="#10b981"
                    fill="#10b981"
                    fillOpacity={0.3}
                  />
                  <Area
                    type="monotone"
                    dataKey="expenses"
                    stackId="2"
                    stroke="#ef4444"
                    fill="#ef4444"
                    fillOpacity={0.3}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

