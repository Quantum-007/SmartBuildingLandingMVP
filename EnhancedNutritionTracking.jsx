import React, { useState } from 'react';
import { Plus, X, TrendingUp, Target } from 'lucide-react';

const EnhancedNutritionTracking = () => {
  const [meals, setMeals] = useState([
    { id: 1, name: "Greek Yogurt with Berries", time: "8:30 AM", calories: 180, carbs: 25, protein: 15, fat: 3 },
    { id: 2, name: "Grilled Chicken Salad", time: "12:45 PM", calories: 320, carbs: 12, protein: 35, fat: 18 },
    { id: 3, name: "Apple with Almond Butter", time: "3:15 PM", calories: 260, carbs: 28, protein: 8, fat: 16 }
  ]);

  const [showAddMeal, setShowAddMeal] = useState(false);
  const [newMeal, setNewMeal] = useState({
    name: '',
    calories: '',
    carbs: '',
    protein: '',
    fat: ''
  });

  const dailyGoals = {
    calories: 2200,
    carbs: 275, // 50% of calories
    protein: 165, // 30% of calories
    fat: 49 // 20% of calories
  };

  const totals = meals.reduce((acc, meal) => ({
    calories: acc.calories + meal.calories,
    carbs: acc.carbs + meal.carbs,
    protein: acc.protein + meal.protein,
    fat: acc.fat + meal.fat
  }), { calories: 0, carbs: 0, protein: 0, fat: 0 });

  const handleAddMeal = (e) => {
    e.preventDefault();
    if (newMeal.name && newMeal.calories) {
      const meal = {
        id: Date.now(),
        name: newMeal.name,
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        calories: parseInt(newMeal.calories) || 0,
        carbs: parseInt(newMeal.carbs) || 0,
        protein: parseInt(newMeal.protein) || 0,
        fat: parseInt(newMeal.fat) || 0
      };
      setMeals([...meals, meal]);
      setNewMeal({ name: '', calories: '', carbs: '', protein: '', fat: '' });
      setShowAddMeal(false);
    }
  };

  const removeMeal = (id) => {
    setMeals(meals.filter(meal => meal.id !== id));
  };

  const getProgressColor = (current, goal) => {
    const percentage = (current / goal) * 100;
    if (percentage >= 90) return 'bg-green-500';
    if (percentage >= 70) return 'bg-yellow-500';
    return 'bg-blue-500';
  };

  const MacroCard = ({ label, current, goal, unit, color }) => (
    <div className="bg-gray-50 rounded-lg p-4">
      <div className="flex items-center justify-between mb-2">
        <span className="text-sm font-medium text-gray-700">{label}</span>
        <span className="text-xs text-gray-500">{unit}</span>
      </div>
      <div className="flex items-end space-x-2 mb-2">
        <span className="text-2xl font-bold text-gray-900">{current}</span>
        <span className="text-sm text-gray-500">/ {goal}</span>
      </div>
      <div className="w-full bg-gray-200 rounded-full h-2">
        <div
          className={`h-2 rounded-full ${color}`}
          style={{ width: `${Math.min((current / goal) * 100, 100)}%` }}
        ></div>
      </div>
      <div className="text-xs text-gray-500 mt-1">
        {Math.round((current / goal) * 100)}% of goal
      </div>
    </div>
  );

  return (
    <div className="space-y-6">
      {/* Daily Overview */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-lg font-semibold text-gray-900">Nutrition Tracking</h3>
          <button
            onClick={() => setShowAddMeal(true)}
            className="bg-gray-900 text-white px-4 py-2 rounded-lg hover:bg-gray-800 transition-colors flex items-center space-x-2"
          >
            <Plus className="w-4 h-4" />
            <span>Add Meal</span>
          </button>
        </div>

        {/* Macro Overview */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <MacroCard
            label="Calories"
            current={totals.calories}
            goal={dailyGoals.calories}
            unit="kcal"
            color="bg-blue-500"
          />
          <MacroCard
            label="Carbs"
            current={totals.carbs}
            goal={dailyGoals.carbs}
            unit="g"
            color="bg-green-500"
          />
          <MacroCard
            label="Protein"
            current={totals.protein}
            goal={dailyGoals.protein}
            unit="g"
            color="bg-red-500"
          />
          <MacroCard
            label="Fat"
            current={totals.fat}
            goal={dailyGoals.fat}
            unit="g"
            color="bg-yellow-500"
          />
        </div>

        {/* Macro Distribution Chart */}
        <div className="bg-gray-50 rounded-lg p-4 mb-6">
          <h4 className="font-medium text-gray-900 mb-3">Macro Distribution</h4>
          <div className="flex items-center space-x-4">
            <div className="flex-1">
              <div className="flex h-4 rounded-full overflow-hidden">
                <div
                  className="bg-green-500"
                  style={{ width: `${(totals.carbs * 4 / (totals.calories || 1)) * 100}%` }}
                ></div>
                <div
                  className="bg-red-500"
                  style={{ width: `${(totals.protein * 4 / (totals.calories || 1)) * 100}%` }}
                ></div>
                <div
                  className="bg-yellow-500"
                  style={{ width: `${(totals.fat * 9 / (totals.calories || 1)) * 100}%` }}
                ></div>
              </div>
            </div>
            <div className="flex items-center space-x-4 text-xs">
              <div className="flex items-center space-x-1">
                <div className="w-3 h-3 bg-green-500 rounded"></div>
                <span>Carbs {Math.round((totals.carbs * 4 / (totals.calories || 1)) * 100)}%</span>
              </div>
              <div className="flex items-center space-x-1">
                <div className="w-3 h-3 bg-red-500 rounded"></div>
                <span>Protein {Math.round((totals.protein * 4 / (totals.calories || 1)) * 100)}%</span>
              </div>
              <div className="flex items-center space-x-1">
                <div className="w-3 h-3 bg-yellow-500 rounded"></div>
                <span>Fat {Math.round((totals.fat * 9 / (totals.calories || 1)) * 100)}%</span>
              </div>
            </div>
          </div>
        </div>

        {/* Meal List */}
        <div className="space-y-3">
          <h4 className="font-medium text-gray-900">Today's Meals</h4>
          {meals.map((meal) => (
            <div key={meal.id} className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
              <div className="flex-1">
                <div className="font-medium text-gray-900">{meal.name}</div>
                <div className="text-sm text-gray-600">{meal.time}</div>
                <div className="flex items-center space-x-4 mt-1 text-xs text-gray-500">
                  <span>{meal.calories} cal</span>
                  <span>{meal.carbs}g carbs</span>
                  <span>{meal.protein}g protein</span>
                  <span>{meal.fat}g fat</span>
                </div>
              </div>
              <button
                onClick={() => removeMeal(meal.id)}
                className="text-gray-400 hover:text-red-500 transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Add Meal Modal */}
      {showAddMeal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl p-6 w-full max-w-md mx-4">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-gray-900">Add Meal</h3>
              <button
                onClick={() => setShowAddMeal(false)}
                className="text-gray-400 hover:text-gray-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleAddMeal} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Meal Name *
                </label>
                <input
                  type="text"
                  value={newMeal.name}
                  onChange={(e) => setNewMeal({ ...newMeal, name: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder="e.g., Grilled Salmon with Rice"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Calories *
                  </label>
                  <input
                    type="number"
                    value={newMeal.calories}
                    onChange={(e) => setNewMeal({ ...newMeal, calories: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    placeholder="250"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Carbs (g)
                  </label>
                  <input
                    type="number"
                    value={newMeal.carbs}
                    onChange={(e) => setNewMeal({ ...newMeal, carbs: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    placeholder="30"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Protein (g)
                  </label>
                  <input
                    type="number"
                    value={newMeal.protein}
                    onChange={(e) => setNewMeal({ ...newMeal, protein: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    placeholder="25"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Fat (g)
                  </label>
                  <input
                    type="number"
                    value={newMeal.fat}
                    onChange={(e) => setNewMeal({ ...newMeal, fat: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    placeholder="10"
                  />
                </div>
              </div>

              <div className="flex space-x-3 pt-4">
                <button
                  type="button"
                  onClick={() => setShowAddMeal(false)}
                  className="flex-1 px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-gray-900 text-white rounded-lg hover:bg-gray-800 transition-colors"
                >
                  Add Meal
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default EnhancedNutritionTracking;

