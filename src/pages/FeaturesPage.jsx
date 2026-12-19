import React from 'react';
import { ArrowLeft, Zap, Shield, Brain, Leaf, Users, TrendingUp, Camera, Thermometer, Droplets, Wind, Battery, Lightbulb } from 'lucide-react';
import { Link } from 'react-router-dom';

const FeaturesPage = () => {
  const features = [
    {
      category: "Energy Systems",
      icon: <Zap className="w-8 h-8" />,
      color: "bg-yellow-500",
      items: [
        "40% operational cost reduction",
        "Automated lighting control with occupancy sensing",
        "Smart HVAC optimization with AI predictions",
        "Battery management and energy storage",
        "Real-time energy consumption monitoring",
        "Maryland neighborhood microgrid export",
        "Automatic power shutoff for unused areas"
      ]
    },
    {
      category: "Quantum Robotics",
      icon: <Users className="w-8 h-8" />,
      color: "bg-blue-500",
      items: [
        "Quantum Patrol Pro - Autonomous inspection robots",
        "Quantum Clean Elite - AI-powered cleaning fleet",
        "Quantum Chef Station - Autonomous food preparation",
        "42% labor cost reduction",
        "97% reliability with 2.8 year ROI",
        "Custom building integration"
      ]
    },
    {
      category: "AI Security & Surveillance",
      icon: <Shield className="w-8 h-8" />,
      color: "bg-red-500",
      items: [
        "Live camera feeds with 4K Ultra HD",
        "Advanced threat detection (99.7% accuracy)",
        "Facial recognition with anti-spoofing",
        "Real-time occupancy analytics",
        "8ms response time edge computing",
        "24/7 continuous monitoring"
      ]
    },
    {
      category: "Health & Environment",
      icon: <Leaf className="w-8 h-8" />,
      color: "bg-green-500",
      items: [
        "Real-time air quality monitoring",
        "Automated water management systems",
        "MERV-16 filtration (99.97% efficiency)",
        "Atmospheric water generation (120 gal/day)",
        "Tenant health monitoring integration",
        "35% sick day reduction"
      ]
    },
    {
      category: "Building Automation",
      icon: <Brain className="w-8 h-8" />,
      color: "bg-purple-500",
      items: [
        "Automatic fan control based on occupancy",
        "Smart water usage optimization",
        "Predictive maintenance scheduling",
        "Temperature control with thermal mapping",
        "Lighting automation with daylight harvesting",
        "Emergency system integration"
      ]
    },
    {
      category: "Analytics & Intelligence",
      icon: <TrendingUp className="w-8 h-8" />,
      color: "bg-indigo-500",
      items: [
        "Predictive analytics for all systems",
        "Real-time dashboard monitoring",
        "Energy usage forecasting",
        "Occupancy pattern analysis",
        "Cost optimization recommendations",
        "Performance benchmarking"
      ]
    }
  ];

  const stats = [
    { label: "Cost Reduction", value: "40%", icon: <TrendingUp className="w-6 h-6" /> },
    { label: "ROI Timeline", value: "3.5yr", icon: <Zap className="w-6 h-6" /> },
    { label: "Implementation", value: "18mo", icon: <Users className="w-6 h-6" /> },
    { label: "Detection Accuracy", value: "99.7%", icon: <Shield className="w-6 h-6" /> }
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <Link to="/" className="flex items-center space-x-2 text-gray-600 hover:text-gray-900">
              <ArrowLeft className="w-5 h-5" />
              <span>Back</span>
            </Link>
            <h1 className="text-xl font-semibold text-gray-900">Features</h1>
            <div></div>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="bg-white py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h1 className="text-4xl font-bold text-gray-900 mb-6">
            Enterprise Building Intelligence
          </h1>
          <p className="text-xl text-gray-600 mb-8 max-w-3xl mx-auto">
            Transform your building with autonomous operations, next-generation energy systems, 
            and AI-powered intelligence that reduces costs by 40% with 3.5 year ROI.
          </p>
          
          {/* Stats Grid */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8 mt-12">
            {stats.map((stat, index) => (
              <div key={index} className="text-center">
                <div className="flex items-center justify-center w-12 h-12 bg-blue-100 rounded-lg mx-auto mb-3">
                  <div className="text-blue-600">{stat.icon}</div>
                </div>
                <div className="text-3xl font-bold text-gray-900 mb-1">{stat.value}</div>
                <div className="text-sm text-gray-600">{stat.label}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features Grid */}
      <section className="py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {features.map((feature, index) => (
              <div key={index} className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow">
                <div className="flex items-center mb-4">
                  <div className={`${feature.color} p-3 rounded-lg text-white mr-4`}>
                    {feature.icon}
                  </div>
                  <h3 className="text-lg font-semibold text-gray-900">{feature.category}</h3>
                </div>
                <ul className="space-y-2">
                  {feature.items.map((item, itemIndex) => (
                    <li key={itemIndex} className="flex items-start">
                      <div className="w-1.5 h-1.5 bg-gray-400 rounded-full mt-2 mr-3 flex-shrink-0"></div>
                      <span className="text-gray-600 text-sm">{item}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Building Automation Details */}
      <section className="bg-white py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-gray-900 mb-4">Complete Building Automation</h2>
            <p className="text-lg text-gray-600">Intelligent control of every building system</p>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-8">
            {[
              { icon: <Lightbulb className="w-8 h-8" />, label: "Smart Lighting", desc: "Automatic control with occupancy sensing" },
              { icon: <Wind className="w-8 h-8" />, label: "HVAC Control", desc: "AI-optimized temperature and air flow" },
              { icon: <Droplets className="w-8 h-8" />, label: "Water Management", desc: "Usage monitoring and leak detection" },
              { icon: <Battery className="w-8 h-8" />, label: "Energy Storage", desc: "Battery management and optimization" },
              { icon: <Thermometer className="w-8 h-8" />, label: "Thermal Control", desc: "Zone-based temperature management" },
              { icon: <Camera className="w-8 h-8" />, label: "Security Cameras", desc: "Live feeds with AI analytics" }
            ].map((item, index) => (
              <div key={index} className="text-center">
                <div className="flex items-center justify-center w-16 h-16 bg-gray-100 rounded-xl mx-auto mb-3">
                  <div className="text-gray-600">{item.icon}</div>
                </div>
                <h4 className="font-semibold text-gray-900 mb-1">{item.label}</h4>
                <p className="text-xs text-gray-600">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Investment Section */}
      <section className="bg-gray-900 text-white py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h2 className="text-3xl font-bold mb-6">Investment & Returns</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mt-8">
            <div className="bg-gray-800 rounded-xl p-6">
              <h3 className="text-xl font-semibold mb-4">Commercial Buildings</h3>
              <div className="text-3xl font-bold text-green-400 mb-2">$4.4M - $8.8M</div>
              <p className="text-gray-300 mb-4">100,000 - 500,000 sq ft implementation</p>
              <div className="flex justify-between text-sm">
                <span>40% Cost Reduction</span>
                <span>$7.3M NPV</span>
              </div>
            </div>
            <div className="bg-gray-800 rounded-xl p-6">
              <h3 className="text-xl font-semibold mb-4">Residential Buildings</h3>
              <div className="text-3xl font-bold text-green-400 mb-2">$3.0M - $4.8M</div>
              <p className="text-gray-300 mb-4">50,000 - 200,000 sq ft implementation</p>
              <div className="flex justify-between text-sm">
                <span>24% IRR</span>
                <span>3.5 Year ROI</span>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};

export default FeaturesPage;

