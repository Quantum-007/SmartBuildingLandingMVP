import { useState, useEffect } from 'react'
import { PremiumCard, PremiumCardHeader, PremiumCardTitle, PremiumCardContent } from '../ui/premium-card'
import { PremiumButton } from '../ui/premium-button'
import { PremiumLineChart, PremiumAreaChart, PremiumBarChart } from '../ui/premium-chart'
import { MetricCard } from '../ui/metric-card'
import { StatusBadge, StatusIndicator } from '../ui/status-indicator'
import { 
  Heart, 
  Activity, 
  Footprints, 
  Zap, 
  Target,
  Plus,
  Calendar,
  TrendingUp,
  Award,
  Clock,
  Scale,
  Thermometer,
  Droplets,
  Moon,
  Sun,
  Apple,
  Dumbbell,
  Timer,
  MapPin,
  Camera,
  Edit,
  Save,
  X
} from 'lucide-react'

// Mock health data
const generateHealthData = () => ({
  dailyMetrics: {
    steps: 8247,
    calories: 2156,
    heartRate: 72,
    sleep: 7.5,
    water: 6,
    weight: 165.2
  },
  
  weeklyData: [
    { name: 'Mon', steps: 7500, calories: 2100, heartRate: 70, sleep: 7.2 },
    { name: 'Tue', steps: 8200, calories: 2200, heartRate: 72, sleep: 7.8 },
    { name: 'Wed', steps: 9100, calories: 2300, heartRate: 74, sleep: 7.1 },
    { name: 'Thu', steps: 7800, calories: 2050, heartRate: 71, sleep: 8.0 },
    { name: 'Fri', steps: 8500, calories: 2180, heartRate: 73, sleep: 7.5 },
    { name: 'Sat', steps: 10200, calories: 2400, heartRate: 75, sleep: 8.2 },
    { name: 'Sun', steps: 8247, calories: 2156, heartRate: 72, sleep: 7.5 }
  ],
  
  workouts: [
    {
      id: 1,
      type: 'Cardio',
      name: 'Morning Run',
      duration: 35,
      calories: 320,
      date: '2024-08-20T07:00:00Z',
      heartRate: { avg: 145, max: 165 },
      notes: 'Great pace, felt energized'
    },
    {
      id: 2,
      type: 'Strength',
      name: 'Upper Body Workout',
      duration: 45,
      calories: 280,
      date: '2024-08-19T18:30:00Z',
      heartRate: { avg: 120, max: 140 },
      notes: 'Increased weights on bench press'
    },
    {
      id: 3,
      type: 'Yoga',
      name: 'Evening Yoga',
      duration: 30,
      calories: 150,
      date: '2024-08-18T19:00:00Z',
      heartRate: { avg: 85, max: 95 },
      notes: 'Relaxing session, improved flexibility'
    }
  ],
  
  meals: [
    {
      id: 1,
      type: 'Breakfast',
      name: 'Oatmeal with Berries',
      calories: 320,
      protein: 12,
      carbs: 58,
      fat: 8,
      time: '2024-08-20T08:00:00Z',
      image: 'breakfast.jpg'
    },
    {
      id: 2,
      type: 'Lunch',
      name: 'Grilled Chicken Salad',
      calories: 450,
      protein: 35,
      carbs: 25,
      fat: 18,
      time: '2024-08-20T12:30:00Z',
      image: 'lunch.jpg'
    },
    {
      id: 3,
      type: 'Snack',
      name: 'Greek Yogurt',
      calories: 150,
      protein: 15,
      carbs: 12,
      fat: 5,
      time: '2024-08-20T15:00:00Z',
      image: 'snack.jpg'
    }
  ],
  
  goals: [
    { id: 1, name: 'Daily Steps', target: 10000, current: 8247, unit: 'steps' },
    { id: 2, name: 'Weekly Workouts', target: 5, current: 3, unit: 'workouts' },
    { id: 3, name: 'Water Intake', target: 8, current: 6, unit: 'glasses' },
    { id: 4, name: 'Sleep Hours', target: 8, current: 7.5, unit: 'hours' }
  ]
})

export default function InteractiveHealthTracking() {
  const [data, setData] = useState(generateHealthData())
  const [selectedTab, setSelectedTab] = useState('overview')
  const [showAddWorkout, setShowAddWorkout] = useState(false)
  const [showAddMeal, setShowAddMeal] = useState(false)
  const [showQuickLog, setShowQuickLog] = useState(false)
  const [newWorkout, setNewWorkout] = useState({
    type: 'Cardio',
    name: '',
    duration: 30,
    calories: 0,
    notes: ''
  })
  const [newMeal, setNewMeal] = useState({
    type: 'Breakfast',
    name: '',
    calories: 0,
    protein: 0,
    carbs: 0,
    fat: 0
  })
  const [quickMetrics, setQuickMetrics] = useState({
    water: 0,
    weight: '',
    sleep: '',
    mood: 'good'
  })

  // Simulate real-time updates
  useEffect(() => {
    const interval = setInterval(() => {
      setData(prev => ({
        ...prev,
        dailyMetrics: {
          ...prev.dailyMetrics,
          steps: prev.dailyMetrics.steps + Math.floor(Math.random() * 10),
          heartRate: 70 + Math.floor(Math.random() * 10),
          calories: prev.dailyMetrics.calories + Math.floor(Math.random() * 5)
        }
      }))
    }, 10000)

    return () => clearInterval(interval)
  }, [])

  const tabs = [
    { id: 'overview', label: 'Overview', icon: Activity },
    { id: 'workouts', label: 'Workouts', icon: Dumbbell },
    { id: 'nutrition', label: 'Nutrition', icon: Apple },
    { id: 'goals', label: 'Goals', icon: Target }
  ]

  const handleAddWorkout = () => {
    if (newWorkout.name) {
      const workout = {
        id: data.workouts.length + 1,
        ...newWorkout,
        date: new Date().toISOString(),
        heartRate: { avg: 120, max: 150 }
      }
      
      setData(prev => ({
        ...prev,
        workouts: [workout, ...prev.workouts]
      }))
      
      setNewWorkout({
        type: 'Cardio',
        name: '',
        duration: 30,
        calories: 0,
        notes: ''
      })
      setShowAddWorkout(false)
    }
  }

  const handleAddMeal = () => {
    if (newMeal.name) {
      const meal = {
        id: data.meals.length + 1,
        ...newMeal,
        time: new Date().toISOString(),
        image: 'meal.jpg'
      }
      
      setData(prev => ({
        ...prev,
        meals: [meal, ...prev.meals],
        dailyMetrics: {
          ...prev.dailyMetrics,
          calories: prev.dailyMetrics.calories + newMeal.calories
        }
      }))
      
      setNewMeal({
        type: 'Breakfast',
        name: '',
        calories: 0,
        protein: 0,
        carbs: 0,
        fat: 0
      })
      setShowAddMeal(false)
    }
  }

  const handleQuickLog = () => {
    setData(prev => ({
      ...prev,
      dailyMetrics: {
        ...prev.dailyMetrics,
        water: prev.dailyMetrics.water + quickMetrics.water,
        weight: quickMetrics.weight ? parseFloat(quickMetrics.weight) : prev.dailyMetrics.weight,
        sleep: quickMetrics.sleep ? parseFloat(quickMetrics.sleep) : prev.dailyMetrics.sleep
      }
    }))
    
    setQuickMetrics({
      water: 0,
      weight: '',
      sleep: '',
      mood: 'good'
    })
    setShowQuickLog(false)
  }

  const getGoalProgress = (goal) => {
    return Math.min(100, (goal.current / goal.target) * 100)
  }

  const getGoalStatus = (progress) => {
    if (progress >= 100) return 'success'
    if (progress >= 75) return 'warning'
    return 'error'
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Health Tracking</h1>
          <p className="text-gray-500 mt-1">Monitor your wellness and fitness journey</p>
        </div>
        
        <div className="flex gap-3">
          <PremiumButton
            variant="outline"
            icon={Plus}
            onClick={() => setShowQuickLog(true)}
          >
            Quick Log
          </PremiumButton>
          <PremiumButton
            variant="primary"
            icon={Activity}
          >
            Sync Wearable
          </PremiumButton>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="flex flex-wrap gap-2">
        {tabs.map((tab) => {
          const Icon = tab.icon
          return (
            <button
              key={tab.id}
              onClick={() => setSelectedTab(tab.id)}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                selectedTab === tab.id
                  ? 'bg-purple-600 text-white shadow-sm'
                  : 'bg-white text-gray-600 border border-gray-200 hover:bg-gray-50'
              }`}
            >
              <Icon className="h-4 w-4" />
              {tab.label}
            </button>
          )
        })}
      </div>

      {/* Overview Tab */}
      {selectedTab === 'overview' && (
        <div className="space-y-6">
          {/* Daily Metrics */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            <MetricCard
              title="Steps Today"
              value={data.dailyMetrics.steps}
              change="+12%"
              changeType="positive"
              format="number"
              icon={Footprints}
              variant="success"
            />
            
            <MetricCard
              title="Calories Burned"
              value={data.dailyMetrics.calories}
              change="+8%"
              changeType="positive"
              format="number"
              icon={Zap}
              variant="warning"
            />
            
            <MetricCard
              title="Heart Rate"
              value={data.dailyMetrics.heartRate}
              change="Normal"
              changeType="positive"
              format="number"
              icon={Heart}
              variant="danger"
            />
            
            <MetricCard
              title="Sleep Hours"
              value={data.dailyMetrics.sleep}
              change="+0.5h"
              changeType="positive"
              format="number"
              icon={Moon}
              variant="default"
            />
            
            <MetricCard
              title="Water Intake"
              value={data.dailyMetrics.water}
              change="6/8 glasses"
              changeType="neutral"
              format="number"
              icon={Droplets}
              variant="default"
            />
            
            <MetricCard
              title="Weight"
              value={data.dailyMetrics.weight}
              change="-0.5 lbs"
              changeType="positive"
              format="number"
              icon={Scale}
              variant="default"
            />
          </div>

          {/* Weekly Trends */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <PremiumCard variant="elevated">
              <PremiumCardHeader>
                <PremiumCardTitle>Weekly Activity</PremiumCardTitle>
                <p className="text-sm text-gray-500">Steps and calories over the week</p>
              </PremiumCardHeader>
              <PremiumCardContent>
                <PremiumAreaChart
                  data={data.weeklyData}
                  height={300}
                  areas={[
                    { dataKey: 'steps', color: '#7c3aed', stackId: '1' },
                    { dataKey: 'calories', color: '#10b981', stackId: '2' }
                  ]}
                />
              </PremiumCardContent>
            </PremiumCard>

            <PremiumCard variant="elevated">
              <PremiumCardHeader>
                <PremiumCardTitle>Health Metrics</PremiumCardTitle>
                <p className="text-sm text-gray-500">Heart rate and sleep patterns</p>
              </PremiumCardHeader>
              <PremiumCardContent>
                <PremiumLineChart
                  data={data.weeklyData}
                  height={300}
                  lines={[
                    { dataKey: 'heartRate', color: '#ef4444' },
                    { dataKey: 'sleep', color: '#1e40af' }
                  ]}
                />
              </PremiumCardContent>
            </PremiumCard>
          </div>
        </div>
      )}

      {/* Workouts Tab */}
      {selectedTab === 'workouts' && (
        <div className="space-y-6">
          <div className="flex justify-between items-center">
            <h2 className="text-xl font-semibold text-gray-900">Recent Workouts</h2>
            <PremiumButton
              variant="primary"
              icon={Plus}
              onClick={() => setShowAddWorkout(true)}
            >
              Log Workout
            </PremiumButton>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-4">
            {data.workouts.map((workout) => (
              <PremiumCard key={workout.id} variant="elevated" hover={true}>
                <PremiumCardContent>
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <div className="p-2 bg-purple-100 rounded-lg">
                        <Dumbbell className="h-4 w-4 text-purple-600" />
                      </div>
                      <div>
                        <h3 className="font-semibold text-gray-900">{workout.name}</h3>
                        <p className="text-sm text-gray-500">{workout.type}</p>
                      </div>
                    </div>
                    <StatusBadge status="success" label="Completed" size="sm" />
                  </div>
                  
                  <div className="grid grid-cols-2 gap-4 text-sm mb-3">
                    <div>
                      <span className="text-gray-500">Duration:</span>
                      <p className="font-medium">{workout.duration} min</p>
                    </div>
                    <div>
                      <span className="text-gray-500">Calories:</span>
                      <p className="font-medium">{workout.calories}</p>
                    </div>
                    <div>
                      <span className="text-gray-500">Avg HR:</span>
                      <p className="font-medium">{workout.heartRate.avg} bpm</p>
                    </div>
                    <div>
                      <span className="text-gray-500">Max HR:</span>
                      <p className="font-medium">{workout.heartRate.max} bpm</p>
                    </div>
                  </div>
                  
                  {workout.notes && (
                    <div className="text-sm">
                      <span className="text-gray-500">Notes:</span>
                      <p className="text-gray-700 mt-1">{workout.notes}</p>
                    </div>
                  )}
                  
                  <div className="flex items-center justify-between mt-3 pt-3 border-t border-gray-200">
                    <span className="text-xs text-gray-500">
                      {new Date(workout.date).toLocaleDateString()}
                    </span>
                    <div className="flex gap-2">
                      <button className="p-1 text-gray-400 hover:text-blue-600">
                        <Edit className="h-4 w-4" />
                      </button>
                      <button className="p-1 text-gray-400 hover:text-red-600">
                        <X className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                </PremiumCardContent>
              </PremiumCard>
            ))}
          </div>
        </div>
      )}

      {/* Nutrition Tab */}
      {selectedTab === 'nutrition' && (
        <div className="space-y-6">
          <div className="flex justify-between items-center">
            <h2 className="text-xl font-semibold text-gray-900">Today's Meals</h2>
            <PremiumButton
              variant="primary"
              icon={Plus}
              onClick={() => setShowAddMeal(true)}
            >
              Log Meal
            </PremiumButton>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="space-y-4">
              {data.meals.map((meal) => (
                <PremiumCard key={meal.id} variant="elevated">
                  <PremiumCardContent>
                    <div className="flex items-center gap-4">
                      <div className="w-16 h-16 bg-gray-200 rounded-lg flex items-center justify-center">
                        <Apple className="h-8 w-8 text-gray-400" />
                      </div>
                      
                      <div className="flex-1">
                        <div className="flex items-center justify-between mb-1">
                          <h3 className="font-semibold text-gray-900">{meal.name}</h3>
                          <StatusBadge status="success" label={meal.type} size="sm" />
                        </div>
                        
                        <div className="grid grid-cols-4 gap-2 text-sm">
                          <div>
                            <span className="text-gray-500">Cal:</span>
                            <p className="font-medium">{meal.calories}</p>
                          </div>
                          <div>
                            <span className="text-gray-500">Protein:</span>
                            <p className="font-medium">{meal.protein}g</p>
                          </div>
                          <div>
                            <span className="text-gray-500">Carbs:</span>
                            <p className="font-medium">{meal.carbs}g</p>
                          </div>
                          <div>
                            <span className="text-gray-500">Fat:</span>
                            <p className="font-medium">{meal.fat}g</p>
                          </div>
                        </div>
                        
                        <p className="text-xs text-gray-500 mt-2">
                          {new Date(meal.time).toLocaleTimeString()}
                        </p>
                      </div>
                    </div>
                  </PremiumCardContent>
                </PremiumCard>
              ))}
            </div>

            <PremiumCard variant="elevated">
              <PremiumCardHeader>
                <PremiumCardTitle>Daily Nutrition Summary</PremiumCardTitle>
              </PremiumCardHeader>
              <PremiumCardContent>
                <div className="space-y-4">
                  <div className="flex justify-between items-center">
                    <span className="text-gray-600">Total Calories</span>
                    <span className="font-bold text-2xl text-purple-600">
                      {data.meals.reduce((sum, meal) => sum + meal.calories, 0)}
                    </span>
                  </div>
                  
                  <div className="space-y-3">
                    <div>
                      <div className="flex justify-between text-sm mb-1">
                        <span>Protein</span>
                        <span>{data.meals.reduce((sum, meal) => sum + meal.protein, 0)}g</span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div className="bg-red-500 h-2 rounded-full" style={{ width: '65%' }}></div>
                      </div>
                    </div>
                    
                    <div>
                      <div className="flex justify-between text-sm mb-1">
                        <span>Carbohydrates</span>
                        <span>{data.meals.reduce((sum, meal) => sum + meal.carbs, 0)}g</span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div className="bg-blue-500 h-2 rounded-full" style={{ width: '45%' }}></div>
                      </div>
                    </div>
                    
                    <div>
                      <div className="flex justify-between text-sm mb-1">
                        <span>Fat</span>
                        <span>{data.meals.reduce((sum, meal) => sum + meal.fat, 0)}g</span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div className="bg-yellow-500 h-2 rounded-full" style={{ width: '30%' }}></div>
                      </div>
                    </div>
                  </div>
                </div>
              </PremiumCardContent>
            </PremiumCard>
          </div>
        </div>
      )}

      {/* Goals Tab */}
      {selectedTab === 'goals' && (
        <div className="space-y-6">
          <h2 className="text-xl font-semibold text-gray-900">Health Goals</h2>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {data.goals.map((goal) => {
              const progress = getGoalProgress(goal)
              const status = getGoalStatus(progress)
              
              return (
                <PremiumCard key={goal.id} variant="elevated">
                  <PremiumCardContent>
                    <div className="flex items-center justify-between mb-4">
                      <h3 className="font-semibold text-gray-900">{goal.name}</h3>
                      <StatusBadge 
                        status={status} 
                        label={progress >= 100 ? 'Achieved' : 'In Progress'} 
                        size="sm" 
                      />
                    </div>
                    
                    <div className="mb-4">
                      <div className="flex justify-between text-sm mb-2">
                        <span className="text-gray-600">Progress</span>
                        <span className="font-medium">
                          {goal.current} / {goal.target} {goal.unit}
                        </span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-3">
                        <div 
                          className={`h-3 rounded-full transition-all duration-300 ${
                            status === 'success' ? 'bg-green-500' :
                            status === 'warning' ? 'bg-yellow-500' : 'bg-red-500'
                          }`}
                          style={{ width: `${Math.min(100, progress)}%` }}
                        ></div>
                      </div>
                    </div>
                    
                    <div className="text-center">
                      <span className="text-2xl font-bold text-purple-600">
                        {Math.round(progress)}%
                      </span>
                      <p className="text-sm text-gray-500">Complete</p>
                    </div>
                  </PremiumCardContent>
                </PremiumCard>
              )
            })}
          </div>
        </div>
      )}

      {/* Add Workout Modal */}
      {showAddWorkout && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <PremiumCard className="w-full max-w-md mx-4">
            <PremiumCardHeader>
              <PremiumCardTitle>Log Workout</PremiumCardTitle>
            </PremiumCardHeader>
            <PremiumCardContent>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Workout Name</label>
                  <input
                    type="text"
                    value={newWorkout.name}
                    onChange={(e) => setNewWorkout({...newWorkout, name: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    placeholder="e.g., Morning Run"
                  />
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Type</label>
                    <select
                      value={newWorkout.type}
                      onChange={(e) => setNewWorkout({...newWorkout, type: e.target.value})}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    >
                      <option value="Cardio">Cardio</option>
                      <option value="Strength">Strength</option>
                      <option value="Yoga">Yoga</option>
                      <option value="Sports">Sports</option>
                      <option value="Other">Other</option>
                    </select>
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Duration (min)</label>
                    <input
                      type="number"
                      value={newWorkout.duration}
                      onChange={(e) => setNewWorkout({...newWorkout, duration: parseInt(e.target.value)})}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    />
                  </div>
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Calories Burned</label>
                  <input
                    type="number"
                    value={newWorkout.calories}
                    onChange={(e) => setNewWorkout({...newWorkout, calories: parseInt(e.target.value)})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Notes</label>
                  <textarea
                    value={newWorkout.notes}
                    onChange={(e) => setNewWorkout({...newWorkout, notes: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    rows="3"
                    placeholder="How did it go?"
                  />
                </div>
              </div>
              
              <div className="flex gap-3 mt-6">
                <PremiumButton
                  variant="outline"
                  className="flex-1"
                  onClick={() => setShowAddWorkout(false)}
                >
                  Cancel
                </PremiumButton>
                <PremiumButton
                  variant="primary"
                  className="flex-1"
                  onClick={handleAddWorkout}
                >
                  Log Workout
                </PremiumButton>
              </div>
            </PremiumCardContent>
          </PremiumCard>
        </div>
      )}

      {/* Add Meal Modal */}
      {showAddMeal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <PremiumCard className="w-full max-w-md mx-4">
            <PremiumCardHeader>
              <PremiumCardTitle>Log Meal</PremiumCardTitle>
            </PremiumCardHeader>
            <PremiumCardContent>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Meal Name</label>
                  <input
                    type="text"
                    value={newMeal.name}
                    onChange={(e) => setNewMeal({...newMeal, name: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    placeholder="e.g., Grilled Chicken Salad"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Meal Type</label>
                  <select
                    value={newMeal.type}
                    onChange={(e) => setNewMeal({...newMeal, type: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                  >
                    <option value="Breakfast">Breakfast</option>
                    <option value="Lunch">Lunch</option>
                    <option value="Dinner">Dinner</option>
                    <option value="Snack">Snack</option>
                  </select>
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Calories</label>
                    <input
                      type="number"
                      value={newMeal.calories}
                      onChange={(e) => setNewMeal({...newMeal, calories: parseInt(e.target.value)})}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    />
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Protein (g)</label>
                    <input
                      type="number"
                      value={newMeal.protein}
                      onChange={(e) => setNewMeal({...newMeal, protein: parseInt(e.target.value)})}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    />
                  </div>
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Carbs (g)</label>
                    <input
                      type="number"
                      value={newMeal.carbs}
                      onChange={(e) => setNewMeal({...newMeal, carbs: parseInt(e.target.value)})}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    />
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Fat (g)</label>
                    <input
                      type="number"
                      value={newMeal.fat}
                      onChange={(e) => setNewMeal({...newMeal, fat: parseInt(e.target.value)})}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    />
                  </div>
                </div>
              </div>
              
              <div className="flex gap-3 mt-6">
                <PremiumButton
                  variant="outline"
                  className="flex-1"
                  onClick={() => setShowAddMeal(false)}
                >
                  Cancel
                </PremiumButton>
                <PremiumButton
                  variant="primary"
                  className="flex-1"
                  onClick={handleAddMeal}
                >
                  Log Meal
                </PremiumButton>
              </div>
            </PremiumCardContent>
          </PremiumCard>
        </div>
      )}

      {/* Quick Log Modal */}
      {showQuickLog && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <PremiumCard className="w-full max-w-md mx-4">
            <PremiumCardHeader>
              <PremiumCardTitle>Quick Log</PremiumCardTitle>
              <p className="text-sm text-gray-500">Update your daily metrics</p>
            </PremiumCardHeader>
            <PremiumCardContent>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Water Glasses</label>
                  <input
                    type="number"
                    value={quickMetrics.water}
                    onChange={(e) => setQuickMetrics({...quickMetrics, water: parseInt(e.target.value) || 0})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    placeholder="Number of glasses"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Weight (lbs)</label>
                  <input
                    type="number"
                    step="0.1"
                    value={quickMetrics.weight}
                    onChange={(e) => setQuickMetrics({...quickMetrics, weight: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    placeholder="Current weight"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Sleep Hours</label>
                  <input
                    type="number"
                    step="0.5"
                    value={quickMetrics.sleep}
                    onChange={(e) => setQuickMetrics({...quickMetrics, sleep: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                    placeholder="Hours of sleep"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Mood</label>
                  <select
                    value={quickMetrics.mood}
                    onChange={(e) => setQuickMetrics({...quickMetrics, mood: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                  >
                    <option value="excellent">Excellent</option>
                    <option value="good">Good</option>
                    <option value="okay">Okay</option>
                    <option value="poor">Poor</option>
                  </select>
                </div>
              </div>
              
              <div className="flex gap-3 mt-6">
                <PremiumButton
                  variant="outline"
                  className="flex-1"
                  onClick={() => setShowQuickLog(false)}
                >
                  Cancel
                </PremiumButton>
                <PremiumButton
                  variant="primary"
                  className="flex-1"
                  onClick={handleQuickLog}
                >
                  Save
                </PremiumButton>
              </div>
            </PremiumCardContent>
          </PremiumCard>
        </div>
      )}
    </div>
  )
}

