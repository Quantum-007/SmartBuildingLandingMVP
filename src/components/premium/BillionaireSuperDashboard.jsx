import React, { useState, useEffect, useMemo } from 'react';
import { Link } from 'react-router-dom';
import { LineChart, Line, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, PieChart, Pie, Cell, RadialBarChart, RadialBar } from 'recharts';
import { 
  Wrench, Bot, Shield, AlertTriangle, CheckCircle, Clock, Zap, 
  Camera, Wifi, Thermometer, Droplets, Wind, Battery, 
  Play, Pause, Square, RotateCcw, MapPin, Activity, 
  Calendar, Users, Building, Settings, Bell, Crown,
  Cpu, Smartphone, Tablet, Monitor, Server, Router,
  ArrowUpRight, ArrowDownRight, TrendingUp, Eye,
  ChevronRight, Plus, Filter, Download, RefreshCw
} from 'lucide-react';
import MarylandNeighborhoodPower from '../MarylandNeighborhoodPower';

// Advanced Robot Control Component
function RobotControlCenter() {
  const [robots, setRobots] = useState([
    {
      id: 'clean-001',
      name: 'CleanBot Alpha',
      type: 'cleaning',
      status: 'active',
      battery: 85,
      location: { floor: 12, room: 'Conference Room A' },
      task: 'Deep cleaning conference rooms',
      efficiency: 94,
      uptime: 23.5,
      lastMaintenance: '2024-01-15',
      schedule: ['06:00', '14:00', '22:00'],
      capabilities: ['vacuum', 'mop', 'sanitize', 'window_cleaning']
    },
    {
      id: 'sec-001',
      name: 'SecurityBot Beta',
      type: 'security',
      status: 'patrolling',
      battery: 92,
      location: { floor: 5, room: 'Perimeter Route B' },
      task: 'Security patrol - Zone B',
      efficiency: 98,
      uptime: 47.2,
      lastMaintenance: '2024-01-10',
      schedule: ['24/7'],
      capabilities: ['patrol', 'facial_recognition', 'threat_detection', 'emergency_response']
    },
    {
      id: 'maint-001',
      name: 'MaintenanceBot Gamma',
      type: 'maintenance',
      status: 'charging',
      battery: 45,
      location: { floor: 1, room: 'Charging Station 1' },
      task: 'Charging',
      efficiency: 89,
      uptime: 18.7,
      lastMaintenance: '2024-01-20',
      schedule: ['08:00', '16:00'],
      capabilities: ['hvac_inspection', 'electrical_check', 'plumbing_scan', 'structural_analysis']
    },
    {
      id: 'deliv-001',
      name: 'DeliveryBot Delta',
      type: 'delivery',
      status: 'idle',
      battery: 78,
      location: { floor: 1, room: 'Reception' },
      task: 'Standby',
      efficiency: 91,
      uptime: 12.3,
      lastMaintenance: '2024-01-18',
      schedule: ['09:00-17:00'],
      capabilities: ['package_delivery', 'mail_sorting', 'inventory_transport', 'guest_assistance']
    }
  ]);

  const [selectedRobot, setSelectedRobot] = useState(null);
  const [taskQueue, setTaskQueue] = useState([
    {
      id: 1,
      title: 'Deep Clean Conference Rooms',
      type: 'cleaning',
      priority: 'high',
      assignedTo: 'clean-001',
      status: 'in_progress',
      duration: 120,
      floor: 12,
      progress: 65
    },
    {
      id: 2,
      title: 'Security Sweep - Parking Garage',
      type: 'security',
      priority: 'medium',
      assignedTo: 'sec-001',
      status: 'in_progress',
      duration: 45,
      floor: -1,
      progress: 30
    },
    {
      id: 3,
      title: 'HVAC Filter Inspection',
      type: 'maintenance',
      priority: 'low',
      assignedTo: null,
      status: 'pending',
      duration: 90,
      floor: 15,
      progress: 0
    }
  ]);

  const robotTypeColors = {
    cleaning: '#10b981',
    security: '#3b82f6',
    maintenance: '#f59e0b',
    delivery: '#8b5cf6'
  };

  const statusColors = {
    active: '#10b981',
    patrolling: '#3b82f6',
    charging: '#f59e0b',
    idle: '#6b7280',
    maintenance: '#ef4444'
  };

  const controlRobot = (robotId, action) => {
    setRobots(prev => prev.map(robot => {
      if (robot.id === robotId) {
        switch (action) {
          case 'start':
            return { ...robot, status: 'active' };
          case 'pause':
            return { ...robot, status: 'idle' };
          case 'stop':
            return { ...robot, status: 'idle', task: 'Standby' };
          case 'charge':
            return { ...robot, status: 'charging', task: 'Charging' };
          default:
            return robot;
        }
      }
      return robot;
    }));
  };

  return (
    <div className="space-y-6">
      {/* Robot Fleet Overview */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {robots.map((robot) => (
          <div
            key={robot.id}
            className={`bg-white rounded-xl shadow-sm border-2 p-4 cursor-pointer transition-all duration-200 hover:shadow-lg ${
              selectedRobot?.id === robot.id ? 'border-blue-500 bg-blue-50' : 'border-gray-200'
            }`}
            onClick={() => setSelectedRobot(robot)}
          >
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <Bot className="w-5 h-5" style={{ color: robotTypeColors[robot.type] }} />
                <span className="font-medium text-gray-900 text-sm">{robot.name}</span>
              </div>
              <div
                className="w-3 h-3 rounded-full"
                style={{ backgroundColor: statusColors[robot.status] }}
              ></div>
            </div>
            
            <div className="space-y-2">
              <div className="flex justify-between text-xs">
                <span className="text-gray-600">Battery</span>
                <span className="font-medium">{robot.battery}%</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-1.5">
                <div
                  className="h-1.5 rounded-full transition-all duration-300"
                  style={{
                    width: `${robot.battery}%`,
                    backgroundColor: robot.battery > 50 ? '#10b981' : robot.battery > 20 ? '#f59e0b' : '#ef4444'
                  }}
                ></div>
              </div>
              
              <div className="text-xs text-gray-600">
                <div className="flex items-center gap-1 mb-1">
                  <MapPin className="w-3 h-3" />
                  Floor {robot.location.floor}, {robot.location.room}
                </div>
                <div className="truncate">{robot.task}</div>
              </div>
            </div>
            
            <div className="flex gap-1 mt-3">
              <button
                onClick={(e) => { e.stopPropagation(); controlRobot(robot.id, 'start'); }}
                className="flex-1 p-1 bg-green-100 hover:bg-green-200 text-green-700 rounded text-xs transition-colors"
              >
                <Play className="w-3 h-3 mx-auto" />
              </button>
              <button
                onClick={(e) => { e.stopPropagation(); controlRobot(robot.id, 'pause'); }}
                className="flex-1 p-1 bg-yellow-100 hover:bg-yellow-200 text-yellow-700 rounded text-xs transition-colors"
              >
                <Pause className="w-3 h-3 mx-auto" />
              </button>
              <button
                onClick={(e) => { e.stopPropagation(); controlRobot(robot.id, 'stop'); }}
                className="flex-1 p-1 bg-red-100 hover:bg-red-200 text-red-700 rounded text-xs transition-colors"
              >
                <Square className="w-3 h-3 mx-auto" />
              </button>
              <button
                onClick={(e) => { e.stopPropagation(); controlRobot(robot.id, 'charge'); }}
                className="flex-1 p-1 bg-blue-100 hover:bg-blue-200 text-blue-700 rounded text-xs transition-colors"
              >
                <Battery className="w-3 h-3 mx-auto" />
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* Detailed Robot Control */}
      {selectedRobot && (
        <div className="bg-white rounded-xl shadow-lg border border-gray-200 p-6">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h3 className="text-lg font-semibold text-gray-900">{selectedRobot.name} - Detailed Control</h3>
              <p className="text-sm text-gray-600">Advanced robot management and monitoring</p>
            </div>
            <div className="flex items-center gap-2">
              <span className={`px-3 py-1 rounded-full text-sm font-medium ${
                selectedRobot.status === 'active' ? 'bg-green-100 text-green-700' :
                selectedRobot.status === 'charging' ? 'bg-yellow-100 text-yellow-700' :
                'bg-gray-100 text-gray-700'
              }`}>
                {selectedRobot.status.charAt(0).toUpperCase() + selectedRobot.status.slice(1)}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Robot Stats */}
            <div className="space-y-4">
              <h4 className="font-medium text-gray-900">Performance Metrics</h4>
              <div className="space-y-3">
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-600">Efficiency Rating</span>
                  <span className="font-semibold text-green-600">{selectedRobot.efficiency}%</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-600">Uptime (Hours)</span>
                  <span className="font-semibold text-blue-600">{selectedRobot.uptime}h</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-600">Last Maintenance</span>
                  <span className="font-semibold text-gray-900">{selectedRobot.lastMaintenance}</span>
                </div>
              </div>
            </div>

            {/* Capabilities */}
            <div className="space-y-4">
              <h4 className="font-medium text-gray-900">Capabilities</h4>
              <div className="flex flex-wrap gap-2">
                {selectedRobot.capabilities.map((capability, index) => (
                  <span
                    key={index}
                    className="px-2 py-1 bg-blue-100 text-blue-700 rounded-md text-xs font-medium"
                  >
                    {capability.replace('_', ' ').toUpperCase()}
                  </span>
                ))}
              </div>
            </div>

            {/* Schedule */}
            <div className="space-y-4">
              <h4 className="font-medium text-gray-900">Schedule</h4>
              <div className="space-y-2">
                {selectedRobot.schedule.map((time, index) => (
                  <div key={index} className="flex items-center gap-2 text-sm">
                    <Clock className="w-4 h-4 text-gray-400" />
                    <span>{time}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Task Queue */}
      <div className="bg-white rounded-xl shadow-lg border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-lg font-semibold text-gray-900">Task Queue</h3>
          <button className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors">
            <Plus className="w-4 h-4" />
            New Task
          </button>
        </div>

        <div className="space-y-4">
          {taskQueue.map((task) => (
            <div key={task.id} className="border border-gray-200 rounded-lg p-4">
              <div className="flex items-center justify-between mb-3">
                <div>
                  <h4 className="font-medium text-gray-900">{task.title}</h4>
                  <div className="flex items-center gap-4 text-sm text-gray-600 mt-1">
                    <span>Floor {task.floor}</span>
                    <span>{task.duration} minutes</span>
                    {task.assignedTo && (
                      <span className="text-blue-600">
                        Assigned to {robots.find(r => r.id === task.assignedTo)?.name}
                      </span>
                    )}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                    task.priority === 'high' ? 'bg-red-100 text-red-700' :
                    task.priority === 'medium' ? 'bg-yellow-100 text-yellow-700' :
                    'bg-green-100 text-green-700'
                  }`}>
                    {task.priority.toUpperCase()}
                  </span>
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                    task.status === 'in_progress' ? 'bg-blue-100 text-blue-700' :
                    task.status === 'completed' ? 'bg-green-100 text-green-700' :
                    'bg-gray-100 text-gray-700'
                  }`}>
                    {task.status.replace('_', ' ').toUpperCase()}
                  </span>
                </div>
              </div>
              
              {task.status === 'in_progress' && (
                <div className="mt-3">
                  <div className="flex justify-between text-sm mb-1">
                    <span>Progress</span>
                    <span>{task.progress}%</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div
                      className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                      style={{ width: `${task.progress}%` }}
                    ></div>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// Advanced Maintenance Management
function MaintenanceManagement() {
  const [requests, setRequests] = useState([
    {
      id: 1,
      title: 'HVAC System Malfunction',
      description: 'Floor 15 HVAC unit showing temperature irregularities',
      priority: 'urgent',
      status: 'in_progress',
      location: 'Floor 15, Tower A',
      assignedTo: 'John Smith',
      createdAt: '2024-01-20T10:30:00Z',
      estimatedCompletion: '2024-01-20T16:00:00Z',
      category: 'hvac',
      cost: 1250,
      images: ['hvac-issue-1.jpg', 'hvac-issue-2.jpg']
    },
    {
      id: 2,
      title: 'Elevator Maintenance',
      description: 'Scheduled monthly maintenance for Elevator Bank B',
      priority: 'high',
      status: 'scheduled',
      location: 'Elevator Bank B',
      assignedTo: 'Sarah Johnson',
      createdAt: '2024-01-19T14:15:00Z',
      estimatedCompletion: '2024-01-21T12:00:00Z',
      category: 'elevator',
      cost: 800,
      images: []
    },
    {
      id: 3,
      title: 'Lighting Replacement',
      description: 'Replace LED panels in conference room',
      priority: 'medium',
      status: 'pending',
      location: 'Floor 8, Conference Room',
      assignedTo: 'Mike Wilson',
      createdAt: '2024-01-18T09:45:00Z',
      estimatedCompletion: '2024-01-22T10:00:00Z',
      category: 'electrical',
      cost: 350,
      images: ['lighting-issue.jpg']
    }
  ]);

  const [showNewRequestModal, setShowNewRequestModal] = useState(false);
  const [filterStatus, setFilterStatus] = useState('all');
  const [filterPriority, setFilterPriority] = useState('all');

  const priorityColors = {
    urgent: 'bg-red-100 text-red-700 border-red-200',
    high: 'bg-orange-100 text-orange-700 border-orange-200',
    medium: 'bg-yellow-100 text-yellow-700 border-yellow-200',
    low: 'bg-green-100 text-green-700 border-green-200'
  };

  const statusColors = {
    pending: 'bg-gray-100 text-gray-700 border-gray-200',
    in_progress: 'bg-blue-100 text-blue-700 border-blue-200',
    scheduled: 'bg-purple-100 text-purple-700 border-purple-200',
    completed: 'bg-green-100 text-green-700 border-green-200'
  };

  const filteredRequests = requests.filter(request => {
    const statusMatch = filterStatus === 'all' || request.status === filterStatus;
    const priorityMatch = filterPriority === 'all' || request.priority === filterPriority;
    return statusMatch && priorityMatch;
  });

  const updateRequestStatus = (id, newStatus) => {
    setRequests(prev => prev.map(req => 
      req.id === id ? { ...req, status: newStatus } : req
    ));
  };

  return (
    <div className="space-y-6">
      {/* Header with Filters */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Maintenance Management</h2>
          <p className="text-gray-600">Track and manage all building maintenance requests</p>
        </div>
        
        <div className="flex items-center gap-3">
          <select
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            className="px-3 py-2 border border-gray-200 rounded-lg bg-white text-sm"
          >
            <option value="all">All Status</option>
            <option value="pending">Pending</option>
            <option value="in_progress">In Progress</option>
            <option value="scheduled">Scheduled</option>
            <option value="completed">Completed</option>
          </select>
          
          <select
            value={filterPriority}
            onChange={(e) => setFilterPriority(e.target.value)}
            className="px-3 py-2 border border-gray-200 rounded-lg bg-white text-sm"
          >
            <option value="all">All Priority</option>
            <option value="urgent">Urgent</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
          
          <button
            onClick={() => setShowNewRequestModal(true)}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
          >
            <Plus className="w-4 h-4" />
            New Request
          </button>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-red-100">
              <AlertTriangle className="w-5 h-5 text-red-600" />
            </div>
            <div>
              <div className="text-2xl font-bold text-gray-900">
                {requests.filter(r => r.status === 'pending').length}
              </div>
              <div className="text-sm text-gray-600">Pending</div>
            </div>
          </div>
        </div>
        
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-blue-100">
              <Activity className="w-5 h-5 text-blue-600" />
            </div>
            <div>
              <div className="text-2xl font-bold text-gray-900">
                {requests.filter(r => r.status === 'in_progress').length}
              </div>
              <div className="text-sm text-gray-600">In Progress</div>
            </div>
          </div>
        </div>
        
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-green-100">
              <CheckCircle className="w-5 h-5 text-green-600" />
            </div>
            <div>
              <div className="text-2xl font-bold text-gray-900">
                {requests.filter(r => r.status === 'completed').length}
              </div>
              <div className="text-sm text-gray-600">Completed</div>
            </div>
          </div>
        </div>
        
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-purple-100">
              <Calendar className="w-5 h-5 text-purple-600" />
            </div>
            <div>
              <div className="text-2xl font-bold text-gray-900">
                {requests.filter(r => r.status === 'scheduled').length}
              </div>
              <div className="text-sm text-gray-600">Scheduled</div>
            </div>
          </div>
        </div>
      </div>

      {/* Maintenance Requests List */}
      <div className="space-y-4">
        {filteredRequests.map((request) => (
          <div key={request.id} className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <div className="flex items-start justify-between mb-4">
              <div className="flex-1">
                <div className="flex items-center gap-3 mb-2">
                  <h3 className="text-lg font-semibold text-gray-900">{request.title}</h3>
                  <span className={`px-2 py-1 rounded-full text-xs font-medium border ${priorityColors[request.priority]}`}>
                    {request.priority.toUpperCase()}
                  </span>
                  <span className={`px-2 py-1 rounded-full text-xs font-medium border ${statusColors[request.status]}`}>
                    {request.status.replace('_', ' ').toUpperCase()}
                  </span>
                </div>
                <p className="text-gray-600 mb-3">{request.description}</p>
                <div className="flex items-center gap-6 text-sm text-gray-600">
                  <div className="flex items-center gap-1">
                    <MapPin className="w-4 h-4" />
                    {request.location}
                  </div>
                  <div className="flex items-center gap-1">
                    <Users className="w-4 h-4" />
                    {request.assignedTo}
                  </div>
                  <div className="flex items-center gap-1">
                    <Clock className="w-4 h-4" />
                    {new Date(request.createdAt).toLocaleDateString()}
                  </div>
                  <div className="font-medium text-green-600">
                    ${request.cost.toLocaleString()}
                  </div>
                </div>
              </div>
              
              <div className="flex items-center gap-2">
                {request.status === 'pending' && (
                  <button
                    onClick={() => updateRequestStatus(request.id, 'in_progress')}
                    className="px-3 py-1 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 transition-colors"
                  >
                    Start Work
                  </button>
                )}
                {request.status === 'in_progress' && (
                  <button
                    onClick={() => updateRequestStatus(request.id, 'completed')}
                    className="px-3 py-1 bg-green-600 text-white rounded-lg text-sm hover:bg-green-700 transition-colors"
                  >
                    Complete
                  </button>
                )}
                <button className="p-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors">
                  <Eye className="w-4 h-4" />
                </button>
              </div>
            </div>
            
            {request.images.length > 0 && (
              <div className="flex gap-2 mt-4">
                {request.images.map((image, index) => (
                  <div key={index} className="w-16 h-16 bg-gray-200 rounded-lg flex items-center justify-center">
                    <Camera className="w-6 h-6 text-gray-400" />
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

// Live Security Monitoring
function SecurityMonitoring() {
  const [cameras, setCameras] = useState([
    {
      id: 'cam-001',
      name: 'Main Lobby',
      location: 'Ground Floor, Main Entrance',
      status: 'online',
      recording: true,
      alerts: 2,
      resolution: '4K',
      fps: 30,
      lastActivity: '2:30:00 PM'
    },
    {
      id: 'cam-002',
      name: 'Parking Garage',
      location: 'Level B1, Section A',
      status: 'online',
      recording: true,
      alerts: 0,
      resolution: '1080p',
      fps: 25,
      lastActivity: '2:25:00 PM'
    },
    {
      id: 'cam-003',
      name: 'Elevator Bank A',
      location: 'Floor 1-25, Tower A',
      status: 'online',
      recording: false,
      alerts: 1,
      resolution: '1080p',
      fps: 30,
      lastActivity: '2:28:00 PM'
    },
    {
      id: 'cam-004',
      name: 'Rooftop Access',
      location: 'Floor 25, Tower A',
      status: 'offline',
      recording: false,
      alerts: 5,
      resolution: '1080p',
      fps: 0,
      lastActivity: '12:15:00 PM'
    }
  ]);

  const [selectedCamera, setSelectedCamera] = useState(cameras[0]);
  const [viewMode, setViewMode] = useState('grid');

  return (
    <div className="space-y-6">
      {/* Security Header */}
      <div className="bg-gradient-to-r from-blue-600 to-indigo-600 rounded-xl p-6 text-white">
        <div className="flex items-center gap-3 mb-2">
          <Shield className="w-6 h-6" />
          <h2 className="text-xl font-semibold">Live Security Monitoring</h2>
        </div>
        <p className="text-blue-100">Real-time surveillance and security management</p>
      </div>

      {/* Camera Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-green-100">
              <Camera className="w-5 h-5 text-green-600" />
            </div>
            <div>
              <div className="text-2xl font-bold text-gray-900">
                {cameras.filter(c => c.status === 'online').length}
              </div>
              <div className="text-sm text-gray-600">Online Cameras</div>
            </div>
          </div>
        </div>
        
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-red-100">
              <AlertTriangle className="w-5 h-5 text-red-600" />
            </div>
            <div>
              <div className="text-2xl font-bold text-gray-900">
                {cameras.reduce((acc, c) => acc + c.alerts, 0)}
              </div>
              <div className="text-sm text-gray-600">Active Alerts</div>
            </div>
          </div>
        </div>
        
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-blue-100">
              <Activity className="w-5 h-5 text-blue-600" />
            </div>
            <div>
              <div className="text-2xl font-bold text-gray-900">
                {cameras.filter(c => c.recording).length}
              </div>
              <div className="text-sm text-gray-600">Recording</div>
            </div>
          </div>
        </div>
        
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-purple-100">
              <Eye className="w-5 h-5 text-purple-600" />
            </div>
            <div>
              <div className="text-2xl font-bold text-gray-900">24/7</div>
              <div className="text-sm text-gray-600">Monitoring</div>
            </div>
          </div>
        </div>
      </div>

      {/* Camera Grid */}
      <div className="bg-white rounded-xl shadow-lg border border-gray-200 p-6">
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-lg font-semibold text-gray-900">Live Camera Feeds</h3>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setViewMode('grid')}
              className={`px-3 py-1 rounded-lg text-sm font-medium transition-colors ${
                viewMode === 'grid' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-600'
              }`}
            >
              Grid View
            </button>
            <button
              onClick={() => setViewMode('single')}
              className={`px-3 py-1 rounded-lg text-sm font-medium transition-colors ${
                viewMode === 'single' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-600'
              }`}
            >
              Single View
            </button>
          </div>
        </div>

        {viewMode === 'grid' ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {cameras.map((camera) => (
              <div key={camera.id} className="relative">
                <div className="aspect-video bg-gray-900 rounded-lg overflow-hidden">
                  <div className="w-full h-full flex items-center justify-center">
                    {camera.status === 'online' ? (
                      <div className="text-center text-white">
                        <Camera className="w-12 h-12 mx-auto mb-2 opacity-50" />
                        <div className="text-sm">Live Feed</div>
                        <div className="text-xs opacity-75">{camera.resolution} • {camera.fps}fps</div>
                      </div>
                    ) : (
                      <div className="text-center text-gray-400">
                        <Camera className="w-12 h-12 mx-auto mb-2 opacity-30" />
                        <div className="text-sm">Camera Offline</div>
                      </div>
                    )}
                  </div>
                  
                  {/* Status Indicators */}
                  <div className="absolute top-2 left-2 flex gap-2">
                    <div className={`px-2 py-1 rounded text-xs font-medium ${
                      camera.status === 'online' ? 'bg-green-600 text-white' : 'bg-red-600 text-white'
                    }`}>
                      {camera.status}
                    </div>
                    {camera.recording && (
                      <div className="bg-red-600 text-white px-2 py-1 rounded text-xs font-medium flex items-center gap-1">
                        <div className="w-2 h-2 bg-white rounded-full animate-pulse"></div>
                        REC
                      </div>
                    )}
                  </div>
                  
                  {camera.alerts > 0 && (
                    <div className="absolute top-2 right-2 bg-red-600 text-white px-2 py-1 rounded text-xs font-medium">
                      {camera.alerts} alerts
                    </div>
                  )}
                </div>
                
                <div className="mt-2">
                  <h4 className="font-medium text-gray-900">{camera.name}</h4>
                  <p className="text-sm text-gray-600">{camera.location}</p>
                  <p className="text-xs text-gray-500">{camera.lastActivity}</p>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="space-y-4">
            <div className="aspect-video bg-gray-900 rounded-lg overflow-hidden">
              <div className="w-full h-full flex items-center justify-center text-white">
                <div className="text-center">
                  <Camera className="w-16 h-16 mx-auto mb-4 opacity-50" />
                  <div className="text-lg">{selectedCamera.name} - Live Feed</div>
                  <div className="text-sm opacity-75">{selectedCamera.resolution} • {selectedCamera.fps}fps</div>
                </div>
              </div>
            </div>
            
            <div className="grid grid-cols-4 gap-2">
              {cameras.map((camera) => (
                <button
                  key={camera.id}
                  onClick={() => setSelectedCamera(camera)}
                  className={`aspect-video bg-gray-800 rounded border-2 transition-colors ${
                    selectedCamera.id === camera.id ? 'border-blue-500' : 'border-transparent'
                  }`}
                >
                  <div className="w-full h-full flex items-center justify-center">
                    <Camera className="w-6 h-6 text-white opacity-50" />
                  </div>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// Main Billionaire Super Dashboard
export default function BillionaireSuperDashboard({ className = "" }) {
  const [activeTab, setActiveTab] = useState('overview');

  const tabs = [
    { id: 'overview', label: 'Overview', icon: Crown },
    { id: 'robots', label: 'Robot Control', icon: Bot },
    { id: 'maintenance', label: 'Maintenance', icon: Wrench },
    { id: 'security', label: 'Security', icon: Shield },
    { id: 'microgrid', label: 'Maryland Power', icon: Zap }
  ];

  return (
    <div className={`min-h-screen bg-gradient-to-br from-gray-50 via-blue-50 to-purple-50 ${className}`}>
      {/* Premium Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-xl bg-gradient-to-br from-blue-600 to-purple-600">
                <Building className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-gray-900">QuantumEstate</h1>
                <p className="text-sm text-gray-600">Superintendent Dashboard</p>
              </div>
            </div>
          </div>
          
          <div className="flex items-center gap-4">
            <button className="relative p-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors">
              <Bell className="w-5 h-5" />
              <span className="absolute -top-1 -right-1 w-3 h-3 bg-red-500 rounded-full"></span>
            </button>
            <button className="p-2 text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors">
              <Settings className="w-5 h-5" />
            </button>
            <div className="flex items-center gap-3 pl-4 border-l border-gray-200">
              <div className="w-8 h-8 bg-gradient-to-br from-blue-600 to-purple-600 rounded-full flex items-center justify-center text-white font-semibold text-sm">
                S
              </div>
              <div>
                <div className="font-medium text-gray-900">Superintendent</div>
                <div className="text-xs text-gray-600">Operations Control</div>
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
                  ? 'border-blue-600 text-blue-600'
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
        {activeTab === 'overview' && (
          <div className="space-y-6">
            <div className="bg-gradient-to-r from-indigo-600 to-purple-600 rounded-xl p-6 text-white">
              <div className="flex items-center gap-3 mb-2">
                <Crown className="w-6 h-6" />
                <h2 className="text-xl font-semibold">Superintendent Overview</h2>
              </div>
              <p className="text-indigo-100">Complete building operations and automation control</p>
            </div>
            
            {/* Quick Stats */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
              <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
                <div className="flex items-center gap-3 mb-4">
                  <div className="p-2 rounded-lg bg-red-100">
                    <AlertTriangle className="w-5 h-5 text-red-600" />
                  </div>
                  <div>
                    <div className="text-2xl font-bold text-gray-900">23</div>
                    <div className="text-sm text-gray-600">Open Requests</div>
                  </div>
                </div>
                <div className="text-xs text-red-600 font-medium">3 urgent</div>
              </div>
              
              <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
                <div className="flex items-center gap-3 mb-4">
                  <div className="p-2 rounded-lg bg-green-100">
                    <CheckCircle className="w-5 h-5 text-green-600" />
                  </div>
                  <div>
                    <div className="text-2xl font-bold text-gray-900">8</div>
                    <div className="text-sm text-gray-600">Completed Today</div>
                  </div>
                </div>
                <div className="text-xs text-green-600 font-medium">+2 from yesterday</div>
              </div>
              
              <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
                <div className="flex items-center gap-3 mb-4">
                  <div className="p-2 rounded-lg bg-blue-100">
                    <Bot className="w-5 h-5 text-blue-600" />
                  </div>
                  <div>
                    <div className="text-2xl font-bold text-gray-900">8/12</div>
                    <div className="text-sm text-gray-600">Active Robots</div>
                  </div>
                </div>
                <div className="text-xs text-blue-600 font-medium">67% utilization</div>
              </div>
              
              <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
                <div className="flex items-center gap-3 mb-4">
                  <div className="p-2 rounded-lg bg-purple-100">
                    <Activity className="w-5 h-5 text-purple-600" />
                  </div>
                  <div>
                    <div className="text-2xl font-bold text-gray-900">99.2%</div>
                    <div className="text-sm text-gray-600">System Uptime</div>
                  </div>
                </div>
                <div className="text-xs text-purple-600 font-medium">Last 30 days</div>
              </div>
            </div>
          </div>
        )}
        {activeTab === 'robots' && <RobotControlCenter />}
        {activeTab === 'maintenance' && <MaintenanceManagement />}
        {activeTab === 'security' && <SecurityMonitoring />}
        {activeTab === 'microgrid' && (
          <div className="space-y-4">
            <div className="bg-white rounded-xl border border-gray-200 p-4 flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-gray-900">Maryland neighborhood backup</h3>
                <p className="text-sm text-gray-600">Operate campus export and islanded support for surrounding Bethesda homes.</p>
              </div>
              <Link to="/microgrid" className="text-sm font-medium text-blue-700 hover:text-blue-900">Open full microgrid view</Link>
            </div>
            <MarylandNeighborhoodPower embedded />
          </div>
        )}
      </div>
    </div>
  );
}

