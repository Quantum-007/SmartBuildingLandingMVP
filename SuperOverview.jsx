import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { 
  Wrench, 
  Bot, 
  AlertTriangle, 
  CheckCircle, 
  Clock,
  Users,
  Building,
  Zap
} from 'lucide-react'

export default function SuperOverview({ buildings, selectedBuilding }) {
  // Mock data for superintendent dashboard
  const dashboardData = {
    overview: {
      totalRequests: 23,
      urgentRequests: 3,
      completedToday: 8,
      robotsActive: 8,
      robotsTotal: 12,
      systemUptime: 99.2,
      energyEfficiency: 92.5
    },
    recentRequests: [
      {
        id: 1,
        title: 'HVAC System Malfunction',
        location: 'Floor 15, Tower A',
        priority: 'urgent',
        status: 'in_progress',
        assignedTo: 'John Smith',
        created: '2 hours ago'
      },
      {
        id: 2,
        title: 'Elevator Maintenance',
        location: 'Elevator Bank B',
        priority: 'high',
        status: 'scheduled',
        assignedTo: 'Sarah Johnson',
        created: '4 hours ago'
      },
      {
        id: 3,
        title: 'Lighting Replacement',
        location: 'Floor 8, Conference Room',
        priority: 'medium',
        status: 'pending',
        assignedTo: 'Mike Wilson',
        created: '1 day ago'
      }
    ],
    robotStatus: [
      { id: 1, name: 'Cleaning Robot A1', type: 'cleaning', status: 'active', location: 'Floor 5', battery: 85 },
      { id: 2, name: 'Cleaning Robot A2', type: 'cleaning', status: 'charging', location: 'Dock Station', battery: 45 },
      { id: 3, name: 'Security Drone S1', type: 'security', status: 'active', location: 'Perimeter', battery: 92 },
      { id: 4, name: 'Delivery Robot D1', type: 'delivery', status: 'idle', location: 'Lobby', battery: 78 }
    ]
  }

  const getPriorityColor = (priority) => {
    switch (priority) {
      case 'urgent':
        return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200'
      case 'high':
        return 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200'
      case 'medium':
        return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200'
      default:
        return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200'
    }
  }

  const getStatusColor = (status) => {
    switch (status) {
      case 'urgent':
      case 'in_progress':
        return 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200'
      case 'scheduled':
        return 'bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200'
      case 'completed':
        return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200'
      default:
        return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200'
    }
  }

  const getRobotStatusColor = (status) => {
    switch (status) {
      case 'active':
        return 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200'
      case 'charging':
        return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200'
      case 'maintenance':
        return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200'
      default:
        return 'bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-200'
    }
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Superintendent Overview</h2>
          <p className="text-muted-foreground">
            {selectedBuilding ? `${selectedBuilding.name} Operations` : 'All Buildings Operations'}
          </p>
        </div>
        <Button>
          <Wrench className="h-4 w-4 mr-2" />
          New Request
        </Button>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Open Requests</CardTitle>
            <Wrench className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{dashboardData.overview.totalRequests}</div>
            <div className="flex items-center text-xs text-muted-foreground">
              <AlertTriangle className="h-3 w-3 text-red-500 mr-1" />
              <span className="text-red-500">{dashboardData.overview.urgentRequests} urgent</span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Completed Today</CardTitle>
            <CheckCircle className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{dashboardData.overview.completedToday}</div>
            <p className="text-xs text-muted-foreground">
              +2 from yesterday
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Active Robots</CardTitle>
            <Bot className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {dashboardData.overview.robotsActive}/{dashboardData.overview.robotsTotal}
            </div>
            <Progress 
              value={(dashboardData.overview.robotsActive / dashboardData.overview.robotsTotal) * 100} 
              className="mt-2" 
            />
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">System Uptime</CardTitle>
            <Zap className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{dashboardData.overview.systemUptime}%</div>
            <p className="text-xs text-muted-foreground">
              Last 30 days
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Maintenance Requests */}
        <Card>
          <CardHeader>
            <CardTitle>Recent Maintenance Requests</CardTitle>
            <CardDescription>Latest maintenance and service requests</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {dashboardData.recentRequests.map((request) => (
                <div key={request.id} className="flex items-start space-x-3 p-3 rounded-lg border">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between mb-1">
                      <p className="text-sm font-medium truncate">{request.title}</p>
                      <Badge className={`text-xs ${getPriorityColor(request.priority)}`}>
                        {request.priority}
                      </Badge>
                    </div>
                    <p className="text-xs text-muted-foreground mb-2">{request.location}</p>
                    <div className="flex items-center justify-between">
                      <Badge variant="outline" className={getStatusColor(request.status)}>
                        {request.status.replace('_', ' ')}
                      </Badge>
                      <span className="text-xs text-muted-foreground">{request.created}</span>
                    </div>
                    <p className="text-xs text-muted-foreground mt-1">
                      Assigned to: {request.assignedTo}
                    </p>
                  </div>
                </div>
              ))}
            </div>
            <Button variant="outline" className="w-full mt-4">
              View All Requests
            </Button>
          </CardContent>
        </Card>

        {/* Robot Status */}
        <Card>
          <CardHeader>
            <CardTitle>Robot Status</CardTitle>
            <CardDescription>Current status of robotic systems</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {dashboardData.robotStatus.map((robot) => (
                <div key={robot.id} className="flex items-center justify-between p-3 rounded-lg border">
                  <div className="flex items-center space-x-3">
                    <Bot className="h-8 w-8 text-primary" />
                    <div>
                      <p className="text-sm font-medium">{robot.name}</p>
                      <p className="text-xs text-muted-foreground">{robot.location}</p>
                    </div>
                  </div>
                  <div className="text-right">
                    <Badge className={`text-xs ${getRobotStatusColor(robot.status)} mb-1`}>
                      {robot.status}
                    </Badge>
                    <div className="text-xs text-muted-foreground">
                      Battery: {robot.battery}%
                    </div>
                    <Progress value={robot.battery} className="w-16 h-1 mt-1" />
                  </div>
                </div>
              ))}
            </div>
            <Button variant="outline" className="w-full mt-4">
              Manage Robots
            </Button>
          </CardContent>
        </Card>
      </div>

      {/* Quick Actions */}
      <Card>
        <CardHeader>
          <CardTitle>Quick Actions</CardTitle>
          <CardDescription>Common superintendent tasks</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <Button variant="outline" className="h-20 flex-col">
              <Wrench className="h-6 w-6 mb-2" />
              <span className="text-xs">Create Request</span>
            </Button>
            <Button variant="outline" className="h-20 flex-col">
              <Bot className="h-6 w-6 mb-2" />
              <span className="text-xs">Schedule Robot</span>
            </Button>
            <Button variant="outline" className="h-20 flex-col">
              <Users className="h-6 w-6 mb-2" />
              <span className="text-xs">Assign Task</span>
            </Button>
            <Button variant="outline" className="h-20 flex-col">
              <Building className="h-6 w-6 mb-2" />
              <span className="text-xs">System Check</span>
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

