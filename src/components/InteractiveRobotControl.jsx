import { useState, useEffect } from 'react'
import { PremiumCard, PremiumCardHeader, PremiumCardTitle, PremiumCardContent } from '../ui/premium-card'
import { PremiumButton } from '../ui/premium-button'
import { StatusBadge, StatusIndicator } from '../ui/status-indicator'
import { MetricCard } from '../ui/metric-card'
import { 
  Bot, 
  Play, 
  Pause, 
  Square, 
  RotateCcw,
  Battery,
  MapPin,
  Clock,
  Zap,
  Wrench,
  Trash2,
  Droplets,
  Shield,
  Camera,
  Navigation,
  Settings,
  AlertTriangle,
  CheckCircle,
  Calendar,
  Plus
} from 'lucide-react'

// Mock robot data
const generateRobotData = () => ({
  robots: [
    {
      id: 'RB-001',
      name: 'CleanBot Alpha',
      type: 'cleaning',
      status: 'active',
      battery: 85,
      location: 'Floor 12, Tower A',
      currentTask: 'Cleaning Conference Room A',
      lastMaintenance: '2024-08-15',
      totalHours: 1247,
      coordinates: { x: 150, y: 200 },
      schedule: [
        { time: '06:00', task: 'Lobby cleaning', duration: 60 },
        { time: '08:00', task: 'Office floors', duration: 120 },
        { time: '14:00', task: 'Conference rooms', duration: 90 }
      ]
    },
    {
      id: 'RB-002',
      name: 'SecurityBot Beta',
      type: 'security',
      status: 'patrolling',
      battery: 92,
      location: 'Floor 5, Tower B',
      currentTask: 'Security patrol route B',
      lastMaintenance: '2024-08-10',
      totalHours: 2156,
      coordinates: { x: 300, y: 150 },
      schedule: [
        { time: '00:00', task: 'Night patrol', duration: 480 },
        { time: '12:00', task: 'Perimeter check', duration: 60 },
        { time: '18:00', task: 'Evening patrol', duration: 360 }
      ]
    },
    {
      id: 'RB-003',
      name: 'MaintenanceBot Gamma',
      type: 'maintenance',
      status: 'charging',
      battery: 45,
      location: 'Charging Station 1',
      currentTask: 'Charging',
      lastMaintenance: '2024-08-18',
      totalHours: 892,
      coordinates: { x: 50, y: 50 },
      schedule: [
        { time: '09:00', task: 'HVAC inspection', duration: 180 },
        { time: '15:00', task: 'Electrical checks', duration: 120 }
      ]
    },
    {
      id: 'RB-004',
      name: 'DeliveryBot Delta',
      type: 'delivery',
      status: 'idle',
      battery: 78,
      location: 'Floor 1, Reception',
      currentTask: 'Standby',
      lastMaintenance: '2024-08-12',
      totalHours: 654,
      coordinates: { x: 200, y: 300 },
      schedule: [
        { time: '10:00', task: 'Mail delivery', duration: 90 },
        { time: '16:00', task: 'Package distribution', duration: 60 }
      ]
    }
  ],
  
  tasks: [
    {
      id: 'T-001',
      name: 'Deep Clean Conference Rooms',
      type: 'cleaning',
      priority: 'high',
      estimatedDuration: 120,
      assignedRobot: null,
      status: 'pending',
      scheduledFor: '2024-08-21T09:00:00Z'
    },
    {
      id: 'T-002',
      name: 'Security Sweep - Parking Garage',
      type: 'security',
      priority: 'medium',
      estimatedDuration: 45,
      assignedRobot: 'RB-002',
      status: 'in_progress',
      scheduledFor: '2024-08-20T20:00:00Z'
    },
    {
      id: 'T-003',
      name: 'HVAC Filter Inspection',
      type: 'maintenance',
      priority: 'low',
      estimatedDuration: 90,
      assignedRobot: null,
      status: 'scheduled',
      scheduledFor: '2024-08-22T14:00:00Z'
    }
  ]
})

export default function InteractiveRobotControl() {
  const [data, setData] = useState(generateRobotData())
  const [selectedRobot, setSelectedRobot] = useState(null)
  const [showTaskModal, setShowTaskModal] = useState(false)
  const [showScheduleModal, setShowScheduleModal] = useState(false)
  const [newTask, setNewTask] = useState({
    name: '',
    type: 'cleaning',
    priority: 'medium',
    estimatedDuration: 60,
    scheduledFor: new Date().toISOString().slice(0, 16)
  })

  // Simulate real-time updates
  useEffect(() => {
    const interval = setInterval(() => {
      setData(prev => ({
        ...prev,
        robots: prev.robots.map(robot => ({
          ...robot,
          battery: robot.status === 'charging' 
            ? Math.min(100, robot.battery + 1)
            : Math.max(10, robot.battery - 0.1),
          coordinates: robot.status === 'active' || robot.status === 'patrolling'
            ? {
                x: robot.coordinates.x + (Math.random() - 0.5) * 10,
                y: robot.coordinates.y + (Math.random() - 0.5) * 10
              }
            : robot.coordinates
        }))
      }))
    }, 5000)

    return () => clearInterval(interval)
  }, [])

  const robotTypeIcons = {
    cleaning: Trash2,
    security: Shield,
    maintenance: Wrench,
    delivery: Bot
  }

  const statusColors = {
    active: 'active',
    idle: 'inactive',
    charging: 'warning',
    patrolling: 'active',
    maintenance: 'error'
  }

  const handleRobotControl = (robotId, action) => {
    setData(prev => ({
      ...prev,
      robots: prev.robots.map(robot => {
        if (robot.id === robotId) {
          switch (action) {
            case 'start':
              return { ...robot, status: robot.type === 'security' ? 'patrolling' : 'active' }
            case 'pause':
              return { ...robot, status: 'idle' }
            case 'stop':
              return { ...robot, status: 'idle', currentTask: 'Standby' }
            case 'charge':
              return { ...robot, status: 'charging', currentTask: 'Charging', location: 'Charging Station' }
            default:
              return robot
          }
        }
        return robot
      })
    }))
  }

  const handleAssignTask = (taskId, robotId) => {
    const robot = data.robots.find(r => r.id === robotId)
    const task = data.tasks.find(t => t.id === taskId)
    
    if (robot && task) {
      setData(prev => ({
        ...prev,
        tasks: prev.tasks.map(t => 
          t.id === taskId 
            ? { ...t, assignedRobot: robotId, status: 'assigned' }
            : t
        ),
        robots: prev.robots.map(r =>
          r.id === robotId
            ? { ...r, currentTask: task.name, status: 'active' }
            : r
        )
      }))
    }
  }

  const handleCreateTask = () => {
    if (newTask.name) {
      const task = {
        id: `T-${String(data.tasks.length + 1).padStart(3, '0')}`,
        ...newTask,
        assignedRobot: null,
        status: 'pending'
      }
      
      setData(prev => ({
        ...prev,
        tasks: [...prev.tasks, task]
      }))
      
      setNewTask({
        name: '',
        type: 'cleaning',
        priority: 'medium',
        estimatedDuration: 60,
        scheduledFor: new Date().toISOString().slice(0, 16)
      })
      setShowTaskModal(false)
    }
  }

  const getBatteryColor = (battery) => {
    if (battery > 60) return 'text-green-600'
    if (battery > 30) return 'text-amber-600'
    return 'text-red-600'
  }

  const getAvailableRobots = (taskType) => {
    return data.robots.filter(robot => 
      robot.type === taskType && 
      (robot.status === 'idle' || robot.status === 'charging')
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Robot Control Center</h1>
          <p className="text-gray-500 mt-1">Monitor and control building automation robots</p>
        </div>
        
        <div className="flex gap-3">
          <PremiumButton
            variant="outline"
            icon={Calendar}
            onClick={() => setShowScheduleModal(true)}
          >
            Schedule
          </PremiumButton>
          <PremiumButton
            variant="primary"
            icon={Plus}
            onClick={() => setShowTaskModal(true)}
          >
            New Task
          </PremiumButton>
        </div>
      </div>

      {/* Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Active Robots"
          value={data.robots.filter(r => r.status === 'active' || r.status === 'patrolling').length}
          icon={Bot}
          variant="success"
        />
        <MetricCard
          title="Idle Robots"
          value={data.robots.filter(r => r.status === 'idle').length}
          icon={Pause}
          variant="default"
        />
        <MetricCard
          title="Charging"
          value={data.robots.filter(r => r.status === 'charging').length}
          icon={Battery}
          variant="warning"
        />
        <MetricCard
          title="Pending Tasks"
          value={data.tasks.filter(t => t.status === 'pending').length}
          icon={Clock}
          variant="default"
        />
      </div>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Robot Fleet */}
        <div className="lg:col-span-2 space-y-4">
          <PremiumCard variant="elevated">
            <PremiumCardHeader>
              <PremiumCardTitle>Robot Fleet Status</PremiumCardTitle>
            </PremiumCardHeader>
            <PremiumCardContent>
              <div className="space-y-4">
                {data.robots.map((robot) => {
                  const TypeIcon = robotTypeIcons[robot.type]
                  return (
                    <div 
                      key={robot.id} 
                      className={`p-4 border rounded-lg cursor-pointer transition-all hover:shadow-md ${
                        selectedRobot?.id === robot.id ? 'border-blue-500 bg-blue-50' : 'border-gray-200'
                      }`}
                      onClick={() => setSelectedRobot(robot)}
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          <div className="p-2 bg-blue-100 rounded-lg">
                            <TypeIcon className="h-5 w-5 text-blue-600" />
                          </div>
                          <div>
                            <h3 className="font-semibold text-gray-900">{robot.name}</h3>
                            <p className="text-sm text-gray-500">{robot.type.charAt(0).toUpperCase() + robot.type.slice(1)} Robot</p>
                          </div>
                        </div>
                        
                        <div className="flex items-center gap-4">
                          <StatusIndicator 
                            status={statusColors[robot.status]} 
                            label={robot.status}
                            showPulse={robot.status === 'active' || robot.status === 'patrolling'}
                          />
                          <div className="flex items-center gap-1">
                            <Battery className={`h-4 w-4 ${getBatteryColor(robot.battery)}`} />
                            <span className={`text-sm font-medium ${getBatteryColor(robot.battery)}`}>
                              {robot.battery}%
                            </span>
                          </div>
                        </div>
                      </div>
                      
                      <div className="mt-3 grid grid-cols-2 gap-4 text-sm">
                        <div>
                          <span className="text-gray-500">Location:</span>
                          <p className="font-medium">{robot.location}</p>
                        </div>
                        <div>
                          <span className="text-gray-500">Current Task:</span>
                          <p className="font-medium">{robot.currentTask}</p>
                        </div>
                      </div>
                      
                      <div className="mt-3 flex gap-2">
                        <PremiumButton
                          variant={robot.status === 'active' || robot.status === 'patrolling' ? 'outline' : 'primary'}
                          size="sm"
                          icon={robot.status === 'active' || robot.status === 'patrolling' ? Pause : Play}
                          onClick={(e) => {
                            e.stopPropagation()
                            handleRobotControl(robot.id, robot.status === 'active' || robot.status === 'patrolling' ? 'pause' : 'start')
                          }}
                        >
                          {robot.status === 'active' || robot.status === 'patrolling' ? 'Pause' : 'Start'}
                        </PremiumButton>
                        
                        <PremiumButton
                          variant="outline"
                          size="sm"
                          icon={Square}
                          onClick={(e) => {
                            e.stopPropagation()
                            handleRobotControl(robot.id, 'stop')
                          }}
                        >
                          Stop
                        </PremiumButton>
                        
                        <PremiumButton
                          variant="outline"
                          size="sm"
                          icon={Battery}
                          onClick={(e) => {
                            e.stopPropagation()
                            handleRobotControl(robot.id, 'charge')
                          }}
                        >
                          Charge
                        </PremiumButton>
                      </div>
                    </div>
                  )
                })}
              </div>
            </PremiumCardContent>
          </PremiumCard>
        </div>

        {/* Control Panel */}
        <div className="space-y-6">
          {selectedRobot && (
            <PremiumCard variant="elevated">
              <PremiumCardHeader>
                <PremiumCardTitle>Robot Details</PremiumCardTitle>
              </PremiumCardHeader>
              <PremiumCardContent>
                <div className="space-y-4">
                  <div className="text-center">
                    <div className="p-4 bg-blue-100 rounded-full w-16 h-16 mx-auto mb-3">
                      {(() => {
                        const TypeIcon = robotTypeIcons[selectedRobot.type]
                        return <TypeIcon className="h-8 w-8 text-blue-600 mx-auto mt-2" />
                      })()}
                    </div>
                    <h3 className="font-semibold text-gray-900">{selectedRobot.name}</h3>
                    <p className="text-sm text-gray-500">{selectedRobot.id}</p>
                  </div>
                  
                  <div className="space-y-3 text-sm">
                    <div className="flex justify-between">
                      <span className="text-gray-500">Status:</span>
                      <StatusBadge status={statusColors[selectedRobot.status]} label={selectedRobot.status} size="sm" />
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Battery:</span>
                      <span className={`font-medium ${getBatteryColor(selectedRobot.battery)}`}>
                        {selectedRobot.battery}%
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Location:</span>
                      <span className="font-medium">{selectedRobot.location}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Total Hours:</span>
                      <span className="font-medium">{selectedRobot.totalHours}h</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Last Maintenance:</span>
                      <span className="font-medium">{selectedRobot.lastMaintenance}</span>
                    </div>
                  </div>
                  
                  <div className="pt-4 border-t border-gray-200">
                    <h4 className="font-medium text-gray-900 mb-2">Today's Schedule</h4>
                    <div className="space-y-2">
                      {selectedRobot.schedule.map((item, index) => (
                        <div key={index} className="flex justify-between text-sm">
                          <span className="text-gray-600">{item.time}</span>
                          <span className="font-medium">{item.task}</span>
                          <span className="text-gray-500">{item.duration}m</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </PremiumCardContent>
            </PremiumCard>
          )}

          {/* Task Queue */}
          <PremiumCard variant="elevated">
            <PremiumCardHeader>
              <PremiumCardTitle>Task Queue</PremiumCardTitle>
            </PremiumCardHeader>
            <PremiumCardContent>
              <div className="space-y-3">
                {data.tasks.map((task) => (
                  <div key={task.id} className="p-3 bg-gray-50 rounded-lg">
                    <div className="flex items-center justify-between mb-2">
                      <h4 className="font-medium text-gray-900 text-sm">{task.name}</h4>
                      <StatusBadge 
                        status={task.status === 'pending' ? 'warning' : task.status === 'in_progress' ? 'active' : 'success'} 
                        label={task.status.replace('_', ' ')} 
                        size="sm" 
                      />
                    </div>
                    
                    <div className="text-xs text-gray-500 space-y-1">
                      <div className="flex justify-between">
                        <span>Type:</span>
                        <span className="font-medium">{task.type}</span>
                      </div>
                      <div className="flex justify-between">
                        <span>Duration:</span>
                        <span className="font-medium">{task.estimatedDuration}m</span>
                      </div>
                      <div className="flex justify-between">
                        <span>Assigned:</span>
                        <span className="font-medium">{task.assignedRobot || 'Unassigned'}</span>
                      </div>
                    </div>
                    
                    {!task.assignedRobot && getAvailableRobots(task.type).length > 0 && (
                      <select
                        onChange={(e) => handleAssignTask(task.id, e.target.value)}
                        className="w-full mt-2 text-xs border border-gray-300 rounded px-2 py-1 focus:outline-none focus:ring-1 focus:ring-blue-500"
                      >
                        <option value="">Assign Robot</option>
                        {getAvailableRobots(task.type).map(robot => (
                          <option key={robot.id} value={robot.id}>{robot.name}</option>
                        ))}
                      </select>
                    )}
                  </div>
                ))}
              </div>
            </PremiumCardContent>
          </PremiumCard>
        </div>
      </div>

      {/* Create Task Modal */}
      {showTaskModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <PremiumCard className="w-full max-w-md mx-4">
            <PremiumCardHeader>
              <PremiumCardTitle>Create New Task</PremiumCardTitle>
            </PremiumCardHeader>
            <PremiumCardContent>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Task Name</label>
                  <input
                    type="text"
                    value={newTask.name}
                    onChange={(e) => setNewTask({...newTask, name: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    placeholder="Enter task name"
                  />
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Type</label>
                    <select
                      value={newTask.type}
                      onChange={(e) => setNewTask({...newTask, type: e.target.value})}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    >
                      <option value="cleaning">Cleaning</option>
                      <option value="security">Security</option>
                      <option value="maintenance">Maintenance</option>
                      <option value="delivery">Delivery</option>
                    </select>
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Priority</label>
                    <select
                      value={newTask.priority}
                      onChange={(e) => setNewTask({...newTask, priority: e.target.value})}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    >
                      <option value="low">Low</option>
                      <option value="medium">Medium</option>
                      <option value="high">High</option>
                    </select>
                  </div>
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Duration (minutes)</label>
                  <input
                    type="number"
                    value={newTask.estimatedDuration}
                    onChange={(e) => setNewTask({...newTask, estimatedDuration: parseInt(e.target.value)})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    min="1"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Scheduled For</label>
                  <input
                    type="datetime-local"
                    value={newTask.scheduledFor}
                    onChange={(e) => setNewTask({...newTask, scheduledFor: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </div>
              
              <div className="flex gap-3 mt-6">
                <PremiumButton
                  variant="outline"
                  className="flex-1"
                  onClick={() => setShowTaskModal(false)}
                >
                  Cancel
                </PremiumButton>
                <PremiumButton
                  variant="primary"
                  className="flex-1"
                  onClick={handleCreateTask}
                >
                  Create Task
                </PremiumButton>
              </div>
            </PremiumCardContent>
          </PremiumCard>
        </div>
      )}
    </div>
  )
}

