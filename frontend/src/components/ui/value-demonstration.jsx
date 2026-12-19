import React, { useState, useEffect } from 'react';
import { 
  TrendingUp, 
  DollarSign, 
  Clock, 
  Shield, 
  Zap, 
  Users,
  CheckCircle,
  ArrowUpRight,
  Target,
  Award
} from 'lucide-react';

// ROI Calculator Component
export function ROICalculator({ className = "" }) {
  const [savings, setSavings] = useState({
    energyCosts: 120000,
    maintenanceCosts: 85000,
    operationalEfficiency: 95000,
    tenantRetention: 150000
  });

  const totalAnnualSavings = Object.values(savings).reduce((sum, value) => sum + value, 0);
  const monthlyROI = totalAnnualSavings / 12;
  const implementationCost = 250000;
  const paybackPeriod = implementationCost / monthlyROI;

  return (
    <div className={`bg-gradient-to-br from-green-50 to-emerald-50 rounded-xl p-6 border border-green-200 ${className}`}>
      <div className="flex items-center gap-3 mb-6">
        <div className="p-2 bg-green-500 rounded-lg">
          <TrendingUp className="w-6 h-6 text-white" />
        </div>
        <div>
          <h3 className="text-xl font-bold text-gray-900">ROI Calculator</h3>
          <p className="text-green-700">Quantified value delivery</p>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 mb-6">
        <div className="bg-white rounded-lg p-4 border border-green-100">
          <div className="text-2xl font-bold text-green-600">${totalAnnualSavings.toLocaleString()}</div>
          <div className="text-sm text-gray-600">Annual Savings</div>
        </div>
        <div className="bg-white rounded-lg p-4 border border-green-100">
          <div className="text-2xl font-bold text-blue-600">{paybackPeriod.toFixed(1)} months</div>
          <div className="text-sm text-gray-600">Payback Period</div>
        </div>
      </div>

      <div className="space-y-3">
        <div className="flex items-center justify-between p-3 bg-white rounded-lg border border-green-100">
          <div className="flex items-center gap-2">
            <Zap className="w-4 h-4 text-yellow-500" />
            <span className="text-sm font-medium">Energy Cost Reduction</span>
          </div>
          <span className="font-bold text-green-600">${savings.energyCosts.toLocaleString()}</span>
        </div>
        
        <div className="flex items-center justify-between p-3 bg-white rounded-lg border border-green-100">
          <div className="flex items-center gap-2">
            <Shield className="w-4 h-4 text-blue-500" />
            <span className="text-sm font-medium">Maintenance Optimization</span>
          </div>
          <span className="font-bold text-green-600">${savings.maintenanceCosts.toLocaleString()}</span>
        </div>
        
        <div className="flex items-center justify-between p-3 bg-white rounded-lg border border-green-100">
          <div className="flex items-center gap-2">
            <Clock className="w-4 h-4 text-purple-500" />
            <span className="text-sm font-medium">Operational Efficiency</span>
          </div>
          <span className="font-bold text-green-600">${savings.operationalEfficiency.toLocaleString()}</span>
        </div>
        
        <div className="flex items-center justify-between p-3 bg-white rounded-lg border border-green-100">
          <div className="flex items-center gap-2">
            <Users className="w-4 h-4 text-indigo-500" />
            <span className="text-sm font-medium">Tenant Retention Value</span>
          </div>
          <span className="font-bold text-green-600">${savings.tenantRetention.toLocaleString()}</span>
        </div>
      </div>
    </div>
  );
}

// Value Proposition Cards
export function ValuePropositionCard({ icon: Icon, title, description, metrics, color = "blue" }) {
  const [isHovered, setIsHovered] = useState(false);
  
  const colorClasses = {
    blue: "from-blue-500 to-blue-600 border-blue-200 bg-blue-50",
    green: "from-green-500 to-green-600 border-green-200 bg-green-50",
    purple: "from-purple-500 to-purple-600 border-purple-200 bg-purple-50",
    amber: "from-amber-500 to-amber-600 border-amber-200 bg-amber-50"
  };

  return (
    <div 
      className={`bg-gradient-to-br ${colorClasses[color]} rounded-xl p-6 border transition-all duration-300 hover:shadow-lg hover:scale-105 cursor-pointer`}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      <div className="flex items-center gap-3 mb-4">
        <div className={`p-3 bg-gradient-to-br ${colorClasses[color].split(' ')[0]} ${colorClasses[color].split(' ')[1]} rounded-lg shadow-lg`}>
          <Icon className="w-6 h-6 text-white" />
        </div>
        <div>
          <h3 className="text-lg font-bold text-gray-900">{title}</h3>
          <p className="text-gray-600 text-sm">{description}</p>
        </div>
      </div>

      <div className="space-y-3">
        {metrics.map((metric, index) => (
          <div key={index} className="flex items-center justify-between">
            <span className="text-sm text-gray-700">{metric.label}</span>
            <div className="flex items-center gap-1">
              <span className="font-bold text-gray-900">{metric.value}</span>
              {metric.trend && (
                <ArrowUpRight className="w-4 h-4 text-green-500" />
              )}
            </div>
          </div>
        ))}
      </div>

      {isHovered && (
        <div className="mt-4 pt-4 border-t border-white/20">
          <div className="flex items-center gap-2 text-sm font-medium text-gray-800">
            <CheckCircle className="w-4 h-4 text-green-600" />
            <span>Proven Results</span>
          </div>
        </div>
      )}
    </div>
  );
}

// Competitive Advantage Showcase
export function CompetitiveAdvantage({ className = "" }) {
  const advantages = [
    {
      title: "AI-Powered Optimization",
      description: "Machine learning algorithms reduce energy costs by 25-40%",
      icon: Target,
      improvement: "40% cost reduction"
    },
    {
      title: "Predictive Maintenance",
      description: "Prevent equipment failures before they occur",
      icon: Shield,
      improvement: "90% uptime guarantee"
    },
    {
      title: "Real-time Analytics",
      description: "Instant insights for immediate decision making",
      icon: TrendingUp,
      improvement: "Real-time data"
    },
    {
      title: "Automated Operations",
      description: "Reduce manual work by 70% with smart automation",
      icon: Award,
      improvement: "70% efficiency gain"
    }
  ];

  return (
    <div className={`bg-white rounded-xl p-6 border border-gray-200 shadow-sm ${className}`}>
      <div className="text-center mb-8">
        <h3 className="text-2xl font-bold text-gray-900 mb-2">Why QuantumEstate Wins</h3>
        <p className="text-gray-600">Competitive advantages that drive real results</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {advantages.map((advantage, index) => (
          <div key={index} className="flex items-start gap-4 p-4 rounded-lg border border-gray-100 hover:border-blue-200 hover:bg-blue-50/50 transition-all duration-200">
            <div className="p-2 bg-blue-500 rounded-lg flex-shrink-0">
              <advantage.icon className="w-5 h-5 text-white" />
            </div>
            <div className="flex-1">
              <h4 className="font-semibold text-gray-900 mb-1">{advantage.title}</h4>
              <p className="text-sm text-gray-600 mb-2">{advantage.description}</p>
              <div className="inline-flex items-center gap-1 px-2 py-1 bg-green-100 text-green-700 rounded-full text-xs font-medium">
                <ArrowUpRight className="w-3 h-3" />
                {advantage.improvement}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// Implementation Timeline
export function ImplementationTimeline({ className = "" }) {
  const phases = [
    {
      phase: "Phase 1",
      title: "System Assessment",
      duration: "Week 1-2",
      description: "Comprehensive building analysis and sensor deployment",
      status: "completed"
    },
    {
      phase: "Phase 2", 
      title: "Core Installation",
      duration: "Week 3-6",
      description: "IoT infrastructure and dashboard deployment",
      status: "in-progress"
    },
    {
      phase: "Phase 3",
      title: "AI Training",
      duration: "Week 7-8", 
      description: "Machine learning model calibration and optimization",
      status: "upcoming"
    },
    {
      phase: "Phase 4",
      title: "Full Deployment",
      duration: "Week 9-10",
      description: "Complete system activation and staff training",
      status: "upcoming"
    }
  ];

  return (
    <div className={`bg-white rounded-xl p-6 border border-gray-200 shadow-sm ${className}`}>
      <h3 className="text-lg font-semibold text-gray-900 mb-6">Implementation Roadmap</h3>
      
      <div className="space-y-4">
        {phases.map((phase, index) => (
          <div key={index} className="flex items-start gap-4">
            <div className="flex flex-col items-center">
              <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold ${
                phase.status === 'completed' ? 'bg-green-500 text-white' :
                phase.status === 'in-progress' ? 'bg-blue-500 text-white' :
                'bg-gray-200 text-gray-600'
              }`}>
                {index + 1}
              </div>
              {index < phases.length - 1 && (
                <div className={`w-0.5 h-8 mt-2 ${
                  phase.status === 'completed' ? 'bg-green-500' : 'bg-gray-200'
                }`} />
              )}
            </div>
            
            <div className="flex-1 pb-4">
              <div className="flex items-center gap-3 mb-1">
                <h4 className="font-semibold text-gray-900">{phase.title}</h4>
                <span className="text-xs px-2 py-1 bg-gray-100 text-gray-600 rounded-full">
                  {phase.duration}
                </span>
              </div>
              <p className="text-sm text-gray-600">{phase.description}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// Success Metrics Dashboard
export function SuccessMetrics({ className = "" }) {
  const [metrics, setMetrics] = useState({
    energySavings: 0,
    costReduction: 0,
    uptime: 0,
    satisfaction: 0
  });

  useEffect(() => {
    const timer = setTimeout(() => {
      setMetrics({
        energySavings: 34.5,
        costReduction: 28.2,
        uptime: 99.7,
        satisfaction: 96.8
      });
    }, 500);

    return () => clearTimeout(timer);
  }, []);

  const metricCards = [
    {
      label: "Energy Savings",
      value: metrics.energySavings,
      unit: "%",
      color: "text-green-600",
      bgColor: "bg-green-50",
      icon: Zap
    },
    {
      label: "Cost Reduction", 
      value: metrics.costReduction,
      unit: "%",
      color: "text-blue-600",
      bgColor: "bg-blue-50",
      icon: DollarSign
    },
    {
      label: "System Uptime",
      value: metrics.uptime,
      unit: "%", 
      color: "text-purple-600",
      bgColor: "bg-purple-50",
      icon: Shield
    },
    {
      label: "Tenant Satisfaction",
      value: metrics.satisfaction,
      unit: "%",
      color: "text-amber-600", 
      bgColor: "bg-amber-50",
      icon: Users
    }
  ];

  return (
    <div className={`bg-white rounded-xl p-6 border border-gray-200 shadow-sm ${className}`}>
      <h3 className="text-lg font-semibold text-gray-900 mb-6">Success Metrics</h3>
      
      <div className="grid grid-cols-2 gap-4">
        {metricCards.map((metric, index) => (
          <div key={index} className={`${metric.bgColor} rounded-lg p-4 border border-gray-100`}>
            <div className="flex items-center gap-2 mb-2">
              <metric.icon className={`w-4 h-4 ${metric.color}`} />
              <span className="text-sm font-medium text-gray-700">{metric.label}</span>
            </div>
            <div className={`text-2xl font-bold ${metric.color}`}>
              {metric.value.toFixed(1)}{metric.unit}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

