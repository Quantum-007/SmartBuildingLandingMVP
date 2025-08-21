import React from 'react';
import { Link } from 'react-router-dom';
import { Building2, ArrowRight, BarChart3, Shield, Users } from 'lucide-react';
import { Button } from '@/components/ui/button';

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-white">
      {/* Header */}
      <header className="border-b border-gray-100">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-8 h-8 bg-gray-900 rounded-lg flex items-center justify-center">
                <Building2 className="w-5 h-5 text-white" />
              </div>
              <span className="text-xl font-semibold text-gray-900">QuantumEstate</span>
            </div>
            <nav className="hidden md:flex items-center space-x-8">
              <Link to="/features" className="text-gray-600 hover:text-gray-900 transition-colors">Features</Link>
              <a href="#dashboards" className="text-gray-600 hover:text-gray-900 transition-colors">Dashboards</a>
              <Link to="/contact" className="text-gray-600 hover:text-gray-900 transition-colors">Contact</Link>
            </nav>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="py-20 px-6">
        <div className="max-w-4xl mx-auto text-center">
          <h1 className="text-5xl md:text-6xl font-bold text-gray-900 mb-6 leading-tight">
            Smart Building
            <br />
            <span className="text-gray-600">Management</span>
          </h1>
          <p className="text-xl text-gray-600 mb-12 max-w-2xl mx-auto leading-relaxed">
            Enterprise-grade platform for intelligent building operations, 
            real-time analytics, and automated facility management.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Button 
              asChild 
              size="lg" 
              className="bg-gray-900 hover:bg-gray-800 text-white px-8 py-3 text-lg"
            >
              <Link to="/owner">
                View Demo
                <ArrowRight className="w-5 h-5 ml-2" />
              </Link>
            </Button>
            <Button 
              variant="outline" 
              size="lg" 
              className="border-gray-300 text-gray-700 hover:bg-gray-50 px-8 py-3 text-lg"
            >
              Learn More
            </Button>
          </div>
        </div>
      </section>

      {/* Dashboard Cards */}
      <section id="dashboards" className="py-20 px-6 bg-gray-50">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-3xl font-bold text-gray-900 mb-4">
              Role-Based Dashboards
            </h2>
            <p className="text-gray-600 text-lg max-w-2xl mx-auto">
              Tailored interfaces for every stakeholder in your building ecosystem
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-8">
            {/* Owner Dashboard */}
            <div className="bg-white rounded-2xl p-8 border border-gray-100 hover:border-gray-200 transition-all duration-300 hover:shadow-lg">
              <div className="w-12 h-12 bg-blue-100 rounded-xl flex items-center justify-center mb-6">
                <BarChart3 className="w-6 h-6 text-blue-600" />
              </div>
              <h3 className="text-xl font-semibold text-gray-900 mb-3">Owner Dashboard</h3>
              <p className="text-gray-600 mb-6 leading-relaxed">
                Financial analytics, portfolio performance, and strategic insights for property owners and investors.
              </p>
              <ul className="space-y-2 mb-8">
                <li className="flex items-center text-sm text-gray-600">
                  <div className="w-1.5 h-1.5 bg-gray-400 rounded-full mr-3"></div>
                  Revenue & NOI Tracking
                </li>
                <li className="flex items-center text-sm text-gray-600">
                  <div className="w-1.5 h-1.5 bg-gray-400 rounded-full mr-3"></div>
                  Portfolio Analytics
                </li>
                <li className="flex items-center text-sm text-gray-600">
                  <div className="w-1.5 h-1.5 bg-gray-400 rounded-full mr-3"></div>
                  Energy Management
                </li>
              </ul>
              <Button asChild variant="outline" className="w-full">
                <Link to="/owner">View Dashboard</Link>
              </Button>
            </div>

            {/* Super Dashboard */}
            <div className="bg-white rounded-2xl p-8 border border-gray-100 hover:border-gray-200 transition-all duration-300 hover:shadow-lg">
              <div className="w-12 h-12 bg-green-100 rounded-xl flex items-center justify-center mb-6">
                <Shield className="w-6 h-6 text-green-600" />
              </div>
              <h3 className="text-xl font-semibold text-gray-900 mb-3">Superintendent</h3>
              <p className="text-gray-600 mb-6 leading-relaxed">
                Maintenance management, security monitoring, and operational control for building superintendents.
              </p>
              <ul className="space-y-2 mb-8">
                <li className="flex items-center text-sm text-gray-600">
                  <div className="w-1.5 h-1.5 bg-gray-400 rounded-full mr-3"></div>
                  Maintenance Requests
                </li>
                <li className="flex items-center text-sm text-gray-600">
                  <div className="w-1.5 h-1.5 bg-gray-400 rounded-full mr-3"></div>
                  Security Systems
                </li>
                <li className="flex items-center text-sm text-gray-600">
                  <div className="w-1.5 h-1.5 bg-gray-400 rounded-full mr-3"></div>
                  Robot Fleet Control
                </li>
              </ul>
              <Button asChild variant="outline" className="w-full">
                <Link to="/super">View Dashboard</Link>
              </Button>
            </div>

            {/* Employee Dashboard */}
            <div className="bg-white rounded-2xl p-8 border border-gray-100 hover:border-gray-200 transition-all duration-300 hover:shadow-lg">
              <div className="w-12 h-12 bg-purple-100 rounded-xl flex items-center justify-center mb-6">
                <Users className="w-6 h-6 text-purple-600" />
              </div>
              <h3 className="text-xl font-semibold text-gray-900 mb-3">Employee</h3>
              <p className="text-gray-600 mb-6 leading-relaxed">
                Personal wellness tracking, building services, and employee-focused features.
              </p>
              <ul className="space-y-2 mb-8">
                <li className="flex items-center text-sm text-gray-600">
                  <div className="w-1.5 h-1.5 bg-gray-400 rounded-full mr-3"></div>
                  Health & Wellness
                </li>
                <li className="flex items-center text-sm text-gray-600">
                  <div className="w-1.5 h-1.5 bg-gray-400 rounded-full mr-3"></div>
                  Nutrition Tracking
                </li>
                <li className="flex items-center text-sm text-gray-600">
                  <div className="w-1.5 h-1.5 bg-gray-400 rounded-full mr-3"></div>
                  Building Services
                </li>
              </ul>
              <Button asChild variant="outline" className="w-full">
                <Link to="/employee">View Dashboard</Link>
              </Button>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-12 px-6 border-t border-gray-100">
        <div className="max-w-7xl mx-auto text-center">
          <div className="flex items-center justify-center space-x-3 mb-4">
            <div className="w-6 h-6 bg-gray-900 rounded-lg flex items-center justify-center">
              <Building2 className="w-4 h-4 text-white" />
            </div>
            <span className="text-lg font-semibold text-gray-900">QuantumEstate</span>
          </div>
          <p className="text-gray-600">
            © 2024 QuantumEstate. Smart building management platform.
          </p>
        </div>
      </footer>
    </div>
  );
}

