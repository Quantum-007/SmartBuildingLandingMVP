import { Link } from 'react-router-dom'
import { useTheme } from '../contexts/ThemeContext'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Building2, Sun, Moon, User, Shield, Users } from 'lucide-react'

export default function DemoSelector() {
  const { theme, toggleTheme } = useTheme()

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 via-white to-cyan-50 dark:from-gray-900 dark:via-gray-800 dark:to-gray-900 p-4">
      {/* Theme Toggle */}
      <Button
        variant="ghost"
        size="icon"
        onClick={toggleTheme}
        className="absolute top-4 right-4"
      >
        {theme === 'dark' ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
      </Button>

      <div className="w-full max-w-4xl space-y-8">
        {/* Logo and Header */}
        <div className="text-center">
          <div className="flex justify-center mb-6">
            <div className="p-3 bg-primary rounded-2xl">
              <Building2 className="h-12 w-12 text-primary-foreground" />
            </div>
          </div>
          <h1 className="text-4xl font-bold tracking-tight">QuantumEstate</h1>
          <p className="text-muted-foreground mt-2 text-lg">Smart Building Management Platform</p>
          <p className="text-muted-foreground mt-4 max-w-2xl mx-auto">
            Explore our comprehensive smart building management system with role-based dashboards, 
            real-time analytics, and Maryland neighborhood power sharing from the Bethesda campus.
          </p>
        </div>

        {/* Demo Dashboard Cards */}
        <div className="grid md:grid-cols-3 gap-6">
          {/* Owner Dashboard */}
          <Card className="border-0 shadow-2xl hover:shadow-3xl transition-all duration-300 hover:scale-105">
            <CardHeader className="text-center pb-4">
              <div className="flex justify-center mb-4">
                <div className="p-3 bg-blue-100 dark:bg-blue-900 rounded-full">
                  <User className="h-8 w-8 text-blue-600 dark:text-blue-400" />
                </div>
              </div>
              <CardTitle className="text-xl">Owner Dashboard</CardTitle>
              <CardDescription className="text-sm">
                Financial analytics, building performance, and revenue tracking
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2 text-sm text-muted-foreground">
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  <span>Financial Overview & Analytics</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  <span>Occupancy & Revenue Tracking</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  <span>Maryland Neighborhood Power</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  <span>Building Performance Metrics</span>
                </div>
              </div>
              <Link to="/owner" className="block">
                <Button className="w-full mt-4">
                  View Owner Dashboard
                </Button>
              </Link>
            </CardContent>
          </Card>

          {/* Superintendent Dashboard */}
          <Card className="border-0 shadow-2xl hover:shadow-3xl transition-all duration-300 hover:scale-105">
            <CardHeader className="text-center pb-4">
              <div className="flex justify-center mb-4">
                <div className="p-3 bg-emerald-100 dark:bg-emerald-900 rounded-full">
                  <Shield className="h-8 w-8 text-emerald-600 dark:text-emerald-400" />
                </div>
              </div>
              <CardTitle className="text-xl">Superintendent Dashboard</CardTitle>
              <CardDescription className="text-sm">
                Maintenance management, security monitoring, and robot control
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2 text-sm text-muted-foreground">
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  <span>Maintenance Request Management</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  <span>Robot Scheduling & Control</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  <span>Security Monitoring</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  <span>System Alerts & Notifications</span>
                </div>
              </div>
              <Link to="/super" className="block">
                <Button className="w-full mt-4" variant="secondary">
                  View Super Dashboard
                </Button>
              </Link>
            </CardContent>
          </Card>

          {/* Employee Dashboard */}
          <Card className="border-0 shadow-2xl hover:shadow-3xl transition-all duration-300 hover:scale-105">
            <CardHeader className="text-center pb-4">
              <div className="flex justify-center mb-4">
                <div className="p-3 bg-amber-100 dark:bg-amber-900 rounded-full">
                  <Users className="h-8 w-8 text-amber-600 dark:text-amber-400" />
                </div>
              </div>
              <CardTitle className="text-xl">Employee Dashboard</CardTitle>
              <CardDescription className="text-sm">
                Personal health tracking, wellness analytics, and building services
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2 text-sm text-muted-foreground">
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  <span>Health & Wellness Tracking</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  <span>Nutrition & Workout Analytics</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  <span>Building Services Access</span>
                </div>
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  <span>Personal Metrics Dashboard</span>
                </div>
              </div>
              <Link to="/employee" className="block">
                <Button className="w-full mt-4" variant="outline">
                  View Employee Dashboard
                </Button>
              </Link>
            </CardContent>
          </Card>
        </div>

        <Card className="border-0 shadow-2xl">
          <CardHeader>
            <CardTitle>Maryland Neighborhood Power</CardTitle>
            <CardDescription>
              Control campus generation, battery storage, and surplus export to surrounding Bethesda homes.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col sm:flex-row gap-3">
            <Link to="/microgrid" className="flex-1">
              <Button className="w-full">Open microgrid view</Button>
            </Link>
            <Link to="/owner/energy" className="flex-1">
              <Button className="w-full" variant="outline">Energy management</Button>
            </Link>
          </CardContent>
        </Card>

        {/* Footer */}
        <div className="text-center text-sm text-muted-foreground">
          <p className="mb-2">
            This is a comprehensive MVP demonstration of the QuantumEstate smart building platform.
          </p>
          <p>© 2024 QuantumEstate. All rights reserved.</p>
        </div>
      </div>
    </div>
  )
}

