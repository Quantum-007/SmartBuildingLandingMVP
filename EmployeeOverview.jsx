import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { 
  LineChart, 
  Line, 
  AreaChart, 
  Area, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer 
} from 'recharts'
import { 
  Heart, 
  Activity, 
  Apple, 
  Dumbbell, 
  Target,
  TrendingUp,
  Calendar,
  Award,
  MapPin,
  Clock
} from 'lucide-react'

export default function EmployeeOverview({ buildings, selectedBuilding }) {
  // Mock health data for employee
  const healthData = {
    today: {
      steps: 8247,
      stepsGoal: 10000,
      calories: 2150,
      caloriesGoal: 2200,
      heartRate: 72,
      sleepHours: 7.5,
      workoutMinutes: 45
    },
    weeklySteps: [
      { day: 'Mon', steps: 9200, goal: 10000 },
      { day: 'Tue', steps: 8500, goal: 10000 },
      { day: 'Wed', steps: 11200, goal: 10000 },
      { day: 'Thu', steps: 7800, goal: 10000 },
      { day: 'Fri', steps: 9600, goal: 10000 },
      { day: 'Sat', steps: 12400, goal: 10000 },
      { day: 'Sun', steps: 8247, goal: 10000 }
    ],
    heartRateData: [
      { time: '6:00', rate: 65 },
      { time: '9:00', rate: 78 },
      { time: '12:00', rate: 85 },
      { time: '15:00', rate: 92 },
      { time: '18:00', rate: 88 },
      { time: '21:00', rate: 72 }
    ],
    achievements: [
      { id: 1, title: 'Step Master', description: 'Reached 10,000 steps 5 days this week', icon: '🏃', earned: true },
      { id: 2, title: 'Early Bird', description: 'Completed morning workout 3 times', icon: '🌅', earned: true },
      { id: 3, title: 'Hydration Hero', description: 'Drank 8 glasses of water daily', icon: '💧', earned: false },
      { id: 4, title: 'Sleep Champion', description: 'Got 8+ hours of sleep 4 nights', icon: '😴', earned: false }
    ],
    buildingAccess: {
      lastEntry: '8:30 AM',
      floor: 12,
      office: '1205',
      accessLevel: 'Standard Employee',
      upcomingMeetings: 2
    }
  }

  const getStepsProgress = () => {
    return (healthData.today.steps / healthData.today.stepsGoal) * 100
  }

  const getCaloriesProgress = () => {
    return (healthData.today.calories / healthData.today.caloriesGoal) * 100
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Welcome Back!</h2>
          <p className="text-muted-foreground">
            Here's your health and wellness summary for today
          </p>
        </div>
        <div className="flex items-center space-x-2">
          <Button variant="outline" size="sm">
            <Calendar className="h-4 w-4 mr-2" />
            View Calendar
          </Button>
          <Button size="sm">
            <Activity className="h-4 w-4 mr-2" />
            Log Activity
          </Button>
        </div>
      </div>

      {/* Today's Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Steps Today</CardTitle>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{healthData.today.steps.toLocaleString()}</div>
            <div className="text-xs text-muted-foreground mb-2">
              Goal: {healthData.today.stepsGoal.toLocaleString()}
            </div>
            <Progress value={getStepsProgress()} className="h-2" />
            <p className="text-xs text-muted-foreground mt-1">
              {Math.round(getStepsProgress())}% of daily goal
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Heart Rate</CardTitle>
            <Heart className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{healthData.today.heartRate} BPM</div>
            <p className="text-xs text-muted-foreground">
              Resting heart rate
            </p>
            <Badge variant="secondary" className="mt-2 text-xs">
              Normal Range
            </Badge>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Calories</CardTitle>
            <Apple className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{healthData.today.calories}</div>
            <div className="text-xs text-muted-foreground mb-2">
              Goal: {healthData.today.caloriesGoal}
            </div>
            <Progress value={getCaloriesProgress()} className="h-2" />
            <p className="text-xs text-muted-foreground mt-1">
              {Math.round(getCaloriesProgress())}% of daily goal
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Sleep</CardTitle>
            <Clock className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{healthData.today.sleepHours}h</div>
            <p className="text-xs text-muted-foreground">
              Last night's sleep
            </p>
            <Badge variant="secondary" className="mt-2 text-xs">
              Good Quality
            </Badge>
          </CardContent>
        </Card>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Weekly Steps */}
        <Card>
          <CardHeader>
            <CardTitle>Weekly Steps</CardTitle>
            <CardDescription>Your step count over the past week</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={250}>
              <AreaChart data={healthData.weeklySteps}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="day" />
                <YAxis />
                <Tooltip />
                <Area 
                  type="monotone" 
                  dataKey="steps" 
                  stroke="#10B981" 
                  fill="#10B981" 
                  fillOpacity={0.6}
                  name="Steps"
                />
                <Line 
                  type="monotone" 
                  dataKey="goal" 
                  stroke="#EF4444" 
                  strokeDasharray="5 5"
                  name="Goal"
                />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* Heart Rate Trend */}
        <Card>
          <CardHeader>
            <CardTitle>Heart Rate Today</CardTitle>
            <CardDescription>Your heart rate throughout the day</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={250}>
              <LineChart data={healthData.heartRateData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="time" />
                <YAxis />
                <Tooltip />
                <Line 
                  type="monotone" 
                  dataKey="rate" 
                  stroke="#3B82F6" 
                  strokeWidth={3}
                  name="Heart Rate (BPM)"
                />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Bottom Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Achievements */}
        <Card>
          <CardHeader>
            <CardTitle>Achievements</CardTitle>
            <CardDescription>Your recent wellness milestones</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {healthData.achievements.map((achievement) => (
                <div 
                  key={achievement.id} 
                  className={`flex items-center space-x-3 p-3 rounded-lg border ${
                    achievement.earned ? 'bg-green-50 border-green-200 dark:bg-green-900/20' : 'bg-gray-50 border-gray-200 dark:bg-gray-900/20'
                  }`}
                >
                  <div className="text-2xl">{achievement.icon}</div>
                  <div className="flex-1">
                    <p className="text-sm font-medium">{achievement.title}</p>
                    <p className="text-xs text-muted-foreground">{achievement.description}</p>
                  </div>
                  {achievement.earned && (
                    <Award className="h-4 w-4 text-green-600" />
                  )}
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Building Access */}
        <Card>
          <CardHeader>
            <CardTitle>Building Access</CardTitle>
            <CardDescription>Your current building status</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm">Last Entry</span>
              <span className="text-sm font-medium">{healthData.buildingAccess.lastEntry}</span>
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm">Current Location</span>
              <div className="text-right">
                <div className="text-sm font-medium">Floor {healthData.buildingAccess.floor}</div>
                <div className="text-xs text-muted-foreground">Office {healthData.buildingAccess.office}</div>
              </div>
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm">Access Level</span>
              <Badge variant="outline">{healthData.buildingAccess.accessLevel}</Badge>
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-sm">Upcoming Meetings</span>
              <span className="text-sm font-medium">{healthData.buildingAccess.upcomingMeetings}</span>
            </div>
            
            <Button variant="outline" className="w-full mt-4">
              <MapPin className="h-4 w-4 mr-2" />
              View Building Map
            </Button>
          </CardContent>
        </Card>

        {/* Quick Actions */}
        <Card>
          <CardHeader>
            <CardTitle>Quick Actions</CardTitle>
            <CardDescription>Common health and building tasks</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 gap-3">
              <Button variant="outline" className="h-16 flex-col">
                <Dumbbell className="h-5 w-5 mb-1" />
                <span className="text-xs">Log Workout</span>
              </Button>
              <Button variant="outline" className="h-16 flex-col">
                <Apple className="h-5 w-5 mb-1" />
                <span className="text-xs">Log Meal</span>
              </Button>
              <Button variant="outline" className="h-16 flex-col">
                <Heart className="h-5 w-5 mb-1" />
                <span className="text-xs">Health Check</span>
              </Button>
              <Button variant="outline" className="h-16 flex-col">
                <Target className="h-5 w-5 mb-1" />
                <span className="text-xs">Set Goals</span>
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

