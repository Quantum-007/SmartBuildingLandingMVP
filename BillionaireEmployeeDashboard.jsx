import React, { useState, useEffect, useMemo } from 'react';
import { LineChart, Line, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, PieChart, Pie, Cell, RadialBarChart, RadialBar } from 'recharts';
import { 
  Heart, Activity, Footprints, Moon, Droplets, Utensils, 
  Dumbbell, Target, TrendingUp, Award, Calendar, Clock,
  Plus, Minus, Play, Pause, CheckCircle, AlertCircle,
  Coffee, Apple, Sandwich, Pizza, Salad, Fish,
  Building, Users, Thermometer, Wind, Zap, Shield,
  Bell, Settings, Crown, Sparkles, ArrowUpRight,
  ChevronRight, Filter, Download, RefreshCw, Eye,
  MapPin, Car, Bike, Bus, Train, Smartphone
} from 'lucide-react';

// Health Metrics Component
function HealthMetrics() {
  const [healthData, setHealthData] = useState({
    steps: 8247,
    stepsGoal: 10000,
    calories: 2156,
    caloriesGoal: 2400,
    heartRate: 72,
    sleep: 7.5,
    sleepGoal: 8,
    water: 6,
    waterGoal: 8,
    weight: 165,
    bmi: 22.4,
    bodyFat: 15.2,
    muscle: 42.8
  });

  const [weeklyData, setWeeklyData] = useState([
    { day: 'Mon', steps: 9200, calories: 2300, sleep: 7.2, water: 7 },
    { day: 'Tue', steps: 7800, calories: 2100, sleep: 6.8, water: 6 },
    { day: 'Wed', steps: 10500, calories: 2450, sleep: 8.1, water: 8 },
    { day: 'Thu', steps: 8900, calories: 2200, sleep: 7.5, water: 7 },
    { day: 'Fri', steps: 6200, calories: 1950, sleep: 6.2, water: 5 },
    { day: 'Sat', steps: 12000, calories: 2600, sleep: 9.0, water: 9 },
    { day: 'Sun', steps: 8247, calories: 2156, sleep: 7.5, water: 6 }
  ]);

  const getHealthScore = () => {
    const stepsScore = Math.min(100, (healthData.steps / healthData.stepsGoal) * 100);
    const caloriesScore = Math.min(100, (healthData.calories / healthData.caloriesGoal) * 100);
    const sleepScore = Math.min(100, (healthData.sleep / healthData.sleepGoal) * 100);
    const waterScore = Math.min(100, (healthData.water / healthData.waterGoal) * 100);
    
    return Math.round((stepsScore + caloriesScore + sleepScore + waterScore) / 4);
  };

  const healthScore = getHealthScore();

  return (
    <div className="space-y-6">
      {/* Health Score Overview */}
      <div className="bg-gradient-to-r from-green-500 to-emerald-600 rounded-2xl p-6 text-white">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-2xl font-bold mb-1">Health Score</h3>
            <p className="text-green-100">Your overall wellness rating</p>
          </div>
          <div className="text-right">
            <div className="text-4xl font-bold">{healthScore}</div>
            <div className="text-green-100 text-sm">out of 100</div>
          </div>
        </div>
        
        <div className="mt-4 grid grid-cols-4 gap-4">
          <div className="text-center">
            <div className="text-lg font-semibold">{Math.round((healthData.steps / healthData.stepsGoal) * 100)}%</div>
            <div className="text-xs text-green-100">Steps</div>
          </div>
          <div className="text-center">
            <div className="text-lg font-semibold">{Math.round((healthData.calories / healthData.caloriesGoal) * 100)}%</div>
            <div className="text-xs text-green-100">Calories</div>
          </div>
          <div className="text-center">
            <div className="text-lg font-semibold">{Math.round((healthData.sleep / healthData.sleepGoal) * 100)}%</div>
            <div className="text-xs text-green-100">Sleep</div>
          </div>
          <div className="text-center">
            <div className="text-lg font-semibold">{Math.round((healthData.water / healthData.waterGoal) * 100)}%</div>
            <div className="text-xs text-green-100">Hydration</div>
          </div>
        </div>
      </div>

      {/* Key Metrics Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
          <div className="flex items-center gap-3 mb-3">
            <div className="p-2 rounded-lg bg-blue-100">
              <Footprints className="w-5 h-5 text-blue-600" />
            </div>
            <div>
              <div className="text-sm text-gray-600">Steps Today</div>
              <div className="text-2xl font-bold text-gray-900">{healthData.steps.toLocaleString()}</div>
            </div>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div 
              className="bg-blue-600 h-2 rounded-full transition-all duration-300"
              style={{ width: `${Math.min(100, (healthData.steps / healthData.stepsGoal) * 100)}%` }}
            ></div>
          </div>
          <div className="text-xs text-gray-500 mt-1">Goal: {healthData.stepsGoal.toLocaleString()}</div>
        </div>

        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
          <div className="flex items-center gap-3 mb-3">
            <div className="p-2 rounded-lg bg-red-100">
              <Heart className="w-5 h-5 text-red-600" />
            </div>
            <div>
              <div className="text-sm text-gray-600">Heart Rate</div>
              <div className="text-2xl font-bold text-gray-900">{healthData.heartRate} <span className="text-sm text-gray-500">bpm</span></div>
            </div>
          </div>
          <div className="text-xs text-green-600 font-medium">Resting • Normal</div>
        </div>

        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
          <div className="flex items-center gap-3 mb-3">
            <div className="p-2 rounded-lg bg-purple-100">
              <Moon className="w-5 h-5 text-purple-600" />
            </div>
            <div>
              <div className="text-sm text-gray-600">Sleep</div>
              <div className="text-2xl font-bold text-gray-900">{healthData.sleep}h</div>
            </div>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div 
              className="bg-purple-600 h-2 rounded-full transition-all duration-300"
              style={{ width: `${Math.min(100, (healthData.sleep / healthData.sleepGoal) * 100)}%` }}
            ></div>
          </div>
          <div className="text-xs text-gray-500 mt-1">Goal: {healthData.sleepGoal}h</div>
        </div>

        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
          <div className="flex items-center gap-3 mb-3">
            <div className="p-2 rounded-lg bg-cyan-100">
              <Droplets className="w-5 h-5 text-cyan-600" />
            </div>
            <div>
              <div className="text-sm text-gray-600">Water</div>
              <div className="text-2xl font-bold text-gray-900">{healthData.water} <span className="text-sm text-gray-500">cups</span></div>
            </div>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div 
              className="bg-cyan-600 h-2 rounded-full transition-all duration-300"
              style={{ width: `${Math.min(100, (healthData.water / healthData.waterGoal) * 100)}%` }}
            ></div>
          </div>
          <div className="text-xs text-gray-500 mt-1">Goal: {healthData.waterGoal} cups</div>
        </div>
      </div>

      {/* Weekly Trends Chart */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <h4 className="font-semibold text-gray-900 mb-4">Weekly Health Trends</h4>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={weeklyData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="day" stroke="#6b7280" fontSize={12} />
              <YAxis stroke="#6b7280" fontSize={12} />
              <Tooltip 
                contentStyle={{ 
                  backgroundColor: 'white', 
                  border: '1px solid #e5e7eb', 
                  borderRadius: '8px',
                  boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)'
                }}
              />
              <Line type="monotone" dataKey="steps" stroke="#3b82f6" strokeWidth={2} name="Steps" />
              <Line type="monotone" dataKey="sleep" stroke="#8b5cf6" strokeWidth={2} name="Sleep (hrs)" />
              <Line type="monotone" dataKey="water" stroke="#06b6d4" strokeWidth={2} name="Water (cups)" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}

// Nutrition Tracking Component
function NutritionTracking() {
  const [meals, setMeals] = useState([
    {
      id: 1,
      type: 'breakfast',
      time: '08:30 AM',
      items: [
        { name: 'Oatmeal with berries', calories: 320, protein: 12, carbs: 58, fat: 6 },
        { name: 'Greek yogurt', calories: 130, protein: 15, carbs: 9, fat: 6 },
        { name: 'Coffee', calories: 5, protein: 0, carbs: 1, fat: 0 }
      ],
      totalCalories: 455
    },
    {
      id: 2,
      type: 'lunch',
      time: '12:45 PM',
      items: [
        { name: 'Grilled chicken salad', calories: 380, protein: 35, carbs: 12, fat: 22 },
        { name: 'Whole grain roll', calories: 120, protein: 4, carbs: 22, fat: 2 },
        { name: 'Sparkling water', calories: 0, protein: 0, carbs: 0, fat: 0 }
      ],
      totalCalories: 500
    }
  ]);

  const [dailyNutrition, setDailyNutrition] = useState({
    calories: 955,
    caloriesGoal: 2400,
    protein: 66,
    proteinGoal: 120,
    carbs: 102,
    carbsGoal: 300,
    fat: 36,
    fatGoal: 80
  });

  const [quickAddItems] = useState([
    { name: 'Apple', icon: Apple, calories: 95, protein: 0.5, carbs: 25, fat: 0.3 },
    { name: 'Banana', icon: Apple, calories: 105, protein: 1.3, carbs: 27, fat: 0.4 },
    { name: 'Protein Bar', icon: Sandwich, calories: 200, protein: 20, carbs: 22, fat: 7 },
    { name: 'Green Tea', icon: Coffee, calories: 2, protein: 0, carbs: 0, fat: 0 },
    { name: 'Almonds (1oz)', icon: Apple, calories: 164, protein: 6, carbs: 6, fat: 14 },
    { name: 'Greek Yogurt', icon: Coffee, calories: 130, protein: 15, carbs: 9, fat: 6 }
  ]);

  const addQuickItem = (item) => {
    const newMeal = {
      id: Date.now(),
      type: 'snack',
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      items: [item],
      totalCalories: item.calories
    };
    
    setMeals(prev => [...prev, newMeal]);
    setDailyNutrition(prev => ({
      ...prev,
      calories: prev.calories + item.calories,
      protein: prev.protein + item.protein,
      carbs: prev.carbs + item.carbs,
      fat: prev.fat + item.fat
    }));
  };

  const mealIcons = {
    breakfast: Coffee,
    lunch: Sandwich,
    dinner: Pizza,
    snack: Apple
  };

  return (
    <div className="space-y-6">
      {/* Daily Nutrition Overview */}
      <div className="bg-gradient-to-r from-orange-500 to-red-500 rounded-2xl p-6 text-white">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-2xl font-bold">Daily Nutrition</h3>
            <p className="text-orange-100">Track your macros and calories</p>
          </div>
          <div className="text-right">
            <div className="text-3xl font-bold">{dailyNutrition.calories}</div>
            <div className="text-orange-100 text-sm">of {dailyNutrition.caloriesGoal} calories</div>
          </div>
        </div>
        
        <div className="grid grid-cols-3 gap-4">
          <div className="text-center">
            <div className="text-lg font-semibold">{dailyNutrition.protein}g</div>
            <div className="text-xs text-orange-100">Protein ({dailyNutrition.proteinGoal}g)</div>
            <div className="w-full bg-orange-400 rounded-full h-1 mt-1">
              <div 
                className="bg-white h-1 rounded-full"
                style={{ width: `${Math.min(100, (dailyNutrition.protein / dailyNutrition.proteinGoal) * 100)}%` }}
              ></div>
            </div>
          </div>
          <div className="text-center">
            <div className="text-lg font-semibold">{dailyNutrition.carbs}g</div>
            <div className="text-xs text-orange-100">Carbs ({dailyNutrition.carbsGoal}g)</div>
            <div className="w-full bg-orange-400 rounded-full h-1 mt-1">
              <div 
                className="bg-white h-1 rounded-full"
                style={{ width: `${Math.min(100, (dailyNutrition.carbs / dailyNutrition.carbsGoal) * 100)}%` }}
              ></div>
            </div>
          </div>
          <div className="text-center">
            <div className="text-lg font-semibold">{dailyNutrition.fat}g</div>
            <div className="text-xs text-orange-100">Fat ({dailyNutrition.fatGoal}g)</div>
            <div className="w-full bg-orange-400 rounded-full h-1 mt-1">
              <div 
                className="bg-white h-1 rounded-full"
                style={{ width: `${Math.min(100, (dailyNutrition.fat / dailyNutrition.fatGoal) * 100)}%` }}
              ></div>
            </div>
          </div>
        </div>
      </div>

      {/* Quick Add Items */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <h4 className="font-semibold text-gray-900 mb-4">Quick Add</h4>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
          {quickAddItems.map((item, index) => (
            <button
              key={index}
              onClick={() => addQuickItem(item)}
              className="flex flex-col items-center p-3 border border-gray-200 rounded-lg hover:bg-gray-50 hover:border-blue-300 transition-colors"
            >
              <item.icon className="w-6 h-6 text-gray-600 mb-2" />
              <div className="text-sm font-medium text-gray-900">{item.name}</div>
              <div className="text-xs text-gray-500">{item.calories} cal</div>
            </button>
          ))}
        </div>
      </div>

      {/* Meal Log */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-4">
          <h4 className="font-semibold text-gray-900">Today's Meals</h4>
          <button className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors">
            <Plus className="w-4 h-4" />
            Add Meal
          </button>
        </div>
        
        <div className="space-y-4">
          {meals.map((meal) => {
            const MealIcon = mealIcons[meal.type] || Apple;
            return (
              <div key={meal.id} className="border border-gray-200 rounded-lg p-4">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-3">
                    <div className="p-2 rounded-lg bg-gray-100">
                      <MealIcon className="w-5 h-5 text-gray-600" />
                    </div>
                    <div>
                      <h5 className="font-medium text-gray-900 capitalize">{meal.type}</h5>
                      <p className="text-sm text-gray-600">{meal.time}</p>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="font-semibold text-gray-900">{meal.totalCalories} cal</div>
                  </div>
                </div>
                
                <div className="space-y-2">
                  {meal.items.map((item, index) => (
                    <div key={index} className="flex justify-between items-center text-sm">
                      <span className="text-gray-700">{item.name}</span>
                      <div className="flex gap-4 text-gray-500">
                        <span>{item.calories} cal</span>
                        <span>{item.protein}g protein</span>
                        <span>{item.carbs}g carbs</span>
                        <span>{item.fat}g fat</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

// Workout Tracking Component
function WorkoutTracking() {
  const [workouts, setWorkouts] = useState([
    {
      id: 1,
      type: 'strength',
      name: 'Upper Body Strength',
      duration: 45,
      calories: 320,
      date: '2024-01-20',
      exercises: [
        { name: 'Bench Press', sets: 3, reps: 12, weight: 185 },
        { name: 'Pull-ups', sets: 3, reps: 8, weight: 0 },
        { name: 'Shoulder Press', sets: 3, reps: 10, weight: 135 }
      ]
    },
    {
      id: 2,
      type: 'cardio',
      name: 'Morning Run',
      duration: 30,
      calories: 280,
      date: '2024-01-19',
      distance: 3.2,
      pace: '9:22'
    }
  ]);

  const [currentWorkout, setCurrentWorkout] = useState(null);
  const [workoutTimer, setWorkoutTimer] = useState(0);
  const [isWorkoutActive, setIsWorkoutActive] = useState(false);

  const workoutTypes = [
    { type: 'strength', name: 'Strength Training', icon: Dumbbell, color: 'bg-red-100 text-red-600' },
    { type: 'cardio', name: 'Cardio', icon: Activity, color: 'bg-blue-100 text-blue-600' },
    { type: 'yoga', name: 'Yoga', icon: Heart, color: 'bg-purple-100 text-purple-600' },
    { type: 'sports', name: 'Sports', icon: Target, color: 'bg-green-100 text-green-600' }
  ];

  const startWorkout = (type) => {
    setCurrentWorkout({
      type: type.type,
      name: type.name,
      startTime: Date.now(),
      exercises: []
    });
    setIsWorkoutActive(true);
    setWorkoutTimer(0);
  };

  const stopWorkout = () => {
    if (currentWorkout) {
      const newWorkout = {
        ...currentWorkout,
        id: Date.now(),
        duration: Math.round(workoutTimer / 60),
        calories: Math.round(workoutTimer * 4.5), // Rough estimate
        date: new Date().toISOString().split('T')[0]
      };
      setWorkouts(prev => [newWorkout, ...prev]);
    }
    setCurrentWorkout(null);
    setIsWorkoutActive(false);
    setWorkoutTimer(0);
  };

  useEffect(() => {
    let interval;
    if (isWorkoutActive) {
      interval = setInterval(() => {
        setWorkoutTimer(prev => prev + 1);
      }, 1000);
    }
    return () => clearInterval(interval);
  }, [isWorkoutActive]);

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="space-y-6">
      {/* Active Workout */}
      {currentWorkout && (
        <div className="bg-gradient-to-r from-red-500 to-pink-500 rounded-2xl p-6 text-white">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-2xl font-bold">{currentWorkout.name}</h3>
              <p className="text-red-100">Workout in progress</p>
            </div>
            <div className="text-right">
              <div className="text-3xl font-bold">{formatTime(workoutTimer)}</div>
              <div className="text-red-100 text-sm">Duration</div>
            </div>
          </div>
          
          <div className="flex gap-3">
            <button
              onClick={stopWorkout}
              className="flex items-center gap-2 px-4 py-2 bg-white text-red-600 rounded-lg hover:bg-red-50 transition-colors"
            >
              <Square className="w-4 h-4" />
              End Workout
            </button>
            <button className="flex items-center gap-2 px-4 py-2 bg-red-400 text-white rounded-lg hover:bg-red-600 transition-colors">
              <Plus className="w-4 h-4" />
              Add Exercise
            </button>
          </div>
        </div>
      )}

      {/* Quick Start Workout */}
      {!currentWorkout && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
          <h4 className="font-semibold text-gray-900 mb-4">Quick Start Workout</h4>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {workoutTypes.map((type, index) => (
              <button
                key={index}
                onClick={() => startWorkout(type)}
                className="flex flex-col items-center p-4 border border-gray-200 rounded-lg hover:bg-gray-50 hover:border-blue-300 transition-colors"
              >
                <div className={`p-3 rounded-lg ${type.color} mb-3`}>
                  <type.icon className="w-6 h-6" />
                </div>
                <div className="font-medium text-gray-900">{type.name}</div>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Workout History */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-4">
          <h4 className="font-semibold text-gray-900">Recent Workouts</h4>
          <button className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors">
            <Plus className="w-4 h-4" />
            Log Workout
          </button>
        </div>
        
        <div className="space-y-4">
          {workouts.map((workout) => {
            const workoutType = workoutTypes.find(t => t.type === workout.type);
            const WorkoutIcon = workoutType?.icon || Dumbbell;
            
            return (
              <div key={workout.id} className="border border-gray-200 rounded-lg p-4">
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-3">
                    <div className={`p-2 rounded-lg ${workoutType?.color || 'bg-gray-100 text-gray-600'}`}>
                      <WorkoutIcon className="w-5 h-5" />
                    </div>
                    <div>
                      <h5 className="font-medium text-gray-900">{workout.name}</h5>
                      <p className="text-sm text-gray-600">{workout.date}</p>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="font-semibold text-gray-900">{workout.duration} min</div>
                    <div className="text-sm text-gray-600">{workout.calories} cal</div>
                  </div>
                </div>
                
                {workout.exercises && (
                  <div className="space-y-1">
                    {workout.exercises.map((exercise, index) => (
                      <div key={index} className="flex justify-between items-center text-sm text-gray-600">
                        <span>{exercise.name}</span>
                        <span>{exercise.sets} × {exercise.reps} {exercise.weight > 0 && `@ ${exercise.weight}lbs`}</span>
                      </div>
                    ))}
                  </div>
                )}
                
                {workout.distance && (
                  <div className="text-sm text-gray-600">
                    Distance: {workout.distance} miles • Pace: {workout.pace}/mile
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

// Building Services Component
function BuildingServices() {
  const [services, setServices] = useState([
    {
      id: 1,
      name: 'Concierge',
      status: 'available',
      description: 'Personal assistance and information',
      hours: '24/7',
      location: 'Main Lobby',
      contact: 'ext. 100'
    },
    {
      id: 2,
      name: 'Fitness Center',
      status: 'open',
      description: 'State-of-the-art gym and equipment',
      hours: '5:00 AM - 11:00 PM',
      location: 'Floor 2',
      occupancy: 12,
      maxOccupancy: 25
    },
    {
      id: 3,
      name: 'Parking',
      status: 'available',
      description: 'Secure underground parking',
      hours: '24/7',
      location: 'Levels B1-B3',
      available: 23,
      total: 150
    },
    {
      id: 4,
      name: 'Conference Rooms',
      status: 'available',
      description: 'Professional meeting spaces',
      hours: '6:00 AM - 10:00 PM',
      location: 'Floors 5, 10, 15',
      available: 3,
      total: 8
    }
  ]);

  const [requests, setRequests] = useState([
    {
      id: 1,
      service: 'Maintenance',
      description: 'Air conditioning not working properly',
      status: 'pending',
      priority: 'medium',
      submitted: '2024-01-20T10:30:00Z'
    },
    {
      id: 2,
      service: 'Concierge',
      description: 'Package delivery assistance',
      status: 'completed',
      priority: 'low',
      submitted: '2024-01-19T14:15:00Z'
    }
  ]);

  const submitRequest = (serviceType, description, priority) => {
    const newRequest = {
      id: Date.now(),
      service: serviceType,
      description,
      status: 'pending',
      priority,
      submitted: new Date().toISOString()
    };
    setRequests(prev => [newRequest, ...prev]);
  };

  const statusColors = {
    available: 'bg-green-100 text-green-700',
    open: 'bg-blue-100 text-blue-700',
    busy: 'bg-yellow-100 text-yellow-700',
    closed: 'bg-red-100 text-red-700'
  };

  const priorityColors = {
    low: 'bg-green-100 text-green-700',
    medium: 'bg-yellow-100 text-yellow-700',
    high: 'bg-red-100 text-red-700'
  };

  return (
    <div className="space-y-6">
      {/* Building Services Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {services.map((service) => (
          <div key={service.id} className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h4 className="font-semibold text-gray-900 text-lg">{service.name}</h4>
                <p className="text-gray-600 text-sm">{service.description}</p>
              </div>
              <span className={`px-3 py-1 rounded-full text-sm font-medium ${statusColors[service.status]}`}>
                {service.status}
              </span>
            </div>
            
            <div className="space-y-2 text-sm text-gray-600">
              <div className="flex items-center gap-2">
                <Clock className="w-4 h-4" />
                <span>{service.hours}</span>
              </div>
              <div className="flex items-center gap-2">
                <MapPin className="w-4 h-4" />
                <span>{service.location}</span>
              </div>
              {service.contact && (
                <div className="flex items-center gap-2">
                  <Smartphone className="w-4 h-4" />
                  <span>{service.contact}</span>
                </div>
              )}
            </div>
            
            {service.occupancy !== undefined && (
              <div className="mt-4">
                <div className="flex justify-between text-sm mb-1">
                  <span>Current Occupancy</span>
                  <span>{service.occupancy}/{service.maxOccupancy}</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div 
                    className="bg-blue-600 h-2 rounded-full"
                    style={{ width: `${(service.occupancy / service.maxOccupancy) * 100}%` }}
                  ></div>
                </div>
              </div>
            )}
            
            {service.available !== undefined && (
              <div className="mt-4">
                <div className="flex justify-between text-sm mb-1">
                  <span>Available</span>
                  <span>{service.available}/{service.total}</span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div 
                    className="bg-green-600 h-2 rounded-full"
                    style={{ width: `${(service.available / service.total) * 100}%` }}
                  ></div>
                </div>
              </div>
            )}
            
            <button className="w-full mt-4 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors">
              Request Service
            </button>
          </div>
        ))}
      </div>

      {/* Service Requests */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-4">
          <h4 className="font-semibold text-gray-900">My Service Requests</h4>
          <button className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors">
            <Plus className="w-4 h-4" />
            New Request
          </button>
        </div>
        
        <div className="space-y-4">
          {requests.map((request) => (
            <div key={request.id} className="border border-gray-200 rounded-lg p-4">
              <div className="flex items-center justify-between mb-2">
                <div>
                  <h5 className="font-medium text-gray-900">{request.service}</h5>
                  <p className="text-sm text-gray-600">{request.description}</p>
                </div>
                <div className="flex items-center gap-2">
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${priorityColors[request.priority]}`}>
                    {request.priority}
                  </span>
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                    request.status === 'completed' ? 'bg-green-100 text-green-700' :
                    request.status === 'in_progress' ? 'bg-blue-100 text-blue-700' :
                    'bg-gray-100 text-gray-700'
                  }`}>
                    {request.status.replace('_', ' ')}
                  </span>
                </div>
              </div>
              <div className="text-xs text-gray-500">
                Submitted: {new Date(request.submitted).toLocaleString()}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// Main Billionaire Employee Dashboard
export default function BillionaireEmployeeDashboard({ className = "" }) {
  const [activeTab, setActiveTab] = useState('health');

  const tabs = [
    { id: 'health', label: 'Health Metrics', icon: Heart },
    { id: 'nutrition', label: 'Nutrition', icon: Utensils },
    { id: 'workouts', label: 'Workouts', icon: Dumbbell },
    { id: 'services', label: 'Building Services', icon: Building }
  ];

  return (
    <div className={`min-h-screen bg-gradient-to-br from-gray-50 via-green-50 to-blue-50 ${className}`}>
      {/* Premium Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-xl bg-gradient-to-br from-green-600 to-blue-600">
                <Building className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900">QuantumEstate</h1>
                <p className="text-sm text-gray-600">Employee Wellness Hub</p>
              </div>
            </div>
          </div>
          
          <div className="flex items-center gap-4">
            <button className="relative p-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors">
              <Bell className="w-5 h-5" />
              <span className="absolute -top-1 -right-1 w-3 h-3 bg-green-500 rounded-full"></span>
            </button>
            <button className="p-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors">
              <Settings className="w-5 h-5" />
            </button>
            <div className="flex items-center gap-3 pl-4 border-l border-gray-200">
              <div className="w-8 h-8 bg-gradient-to-br from-green-600 to-blue-600 rounded-full flex items-center justify-center text-white font-semibold text-sm">
                E
              </div>
              <div>
                <div className="font-medium text-gray-900">Employee</div>
                <div className="text-xs text-gray-600">Wellness Access</div>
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
                  ? 'border-green-600 text-green-600'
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
        {activeTab === 'health' && <HealthMetrics />}
        {activeTab === 'nutrition' && <NutritionTracking />}
        {activeTab === 'workouts' && <WorkoutTracking />}
        {activeTab === 'services' && <BuildingServices />}
      </div>
    </div>
  );
}

