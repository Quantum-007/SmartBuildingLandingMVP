import { useState, useEffect } from 'react'
import { PremiumCard, PremiumCardHeader, PremiumCardTitle, PremiumCardContent } from '../ui/premium-card'
import { PremiumButton } from '../ui/premium-button'
import { StatusBadge, StatusIndicator } from '../ui/status-indicator'
import { MetricCard } from '../ui/metric-card'
import { 
  Plus, 
  Search, 
  Filter, 
  Calendar,
  Clock,
  User,
  MapPin,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Edit,
  Trash2,
  Eye,
  MessageSquare,
  Camera,
  FileText,
  Wrench,
  Zap,
  Droplets,
  Wind,
  Thermometer
} from 'lucide-react'

// Mock maintenance data
const generateMaintenanceData = () => ({
  requests: [
    {
      id: 'MR-001',
      title: 'HVAC System Malfunction',
      description: 'Air conditioning unit not cooling properly in conference room',
      category: 'HVAC',
      priority: 'urgent',
      status: 'in_progress',
      location: 'Floor 15, Tower A, Conference Room B',
      reportedBy: 'Sarah Johnson',
      assignedTo: 'John Smith',
      createdAt: '2024-08-20T10:30:00Z',
      updatedAt: '2024-08-20T14:15:00Z',
      estimatedCompletion: '2024-08-20T18:00:00Z',
      images: ['hvac-issue-1.jpg', 'hvac-issue-2.jpg'],
      comments: [
        { user: 'John Smith', message: 'Investigating the issue, checking filters first', time: '2024-08-20T14:15:00Z' },
        { user: 'Sarah Johnson', message: 'Temperature is 78°F, should be 72°F', time: '2024-08-20T10:35:00Z' }
      ]
    },
    {
      id: 'MR-002',
      title: 'Elevator Maintenance',
      description: 'Scheduled monthly maintenance for Elevator Bank B',
      category: 'Elevator',
      priority: 'high',
      status: 'scheduled',
      location: 'Elevator Bank B, All Floors',
      reportedBy: 'System',
      assignedTo: 'Mike Wilson',
      createdAt: '2024-08-19T09:00:00Z',
      updatedAt: '2024-08-19T09:00:00Z',
      estimatedCompletion: '2024-08-21T16:00:00Z',
      images: [],
      comments: []
    },
    {
      id: 'MR-003',
      title: 'Lighting Replacement',
      description: 'LED lights flickering in hallway, need replacement',
      category: 'Electrical',
      priority: 'medium',
      status: 'pending',
      location: 'Floor 8, Tower A, Main Hallway',
      reportedBy: 'David Chen',
      assignedTo: null,
      createdAt: '2024-08-18T16:45:00Z',
      updatedAt: '2024-08-18T16:45:00Z',
      estimatedCompletion: null,
      images: ['lighting-issue.jpg'],
      comments: []
    },
    {
      id: 'MR-004',
      title: 'Water Leak Repair',
      description: 'Small water leak detected in restroom sink',
      category: 'Plumbing',
      priority: 'high',
      status: 'completed',
      location: 'Floor 12, Tower B, Restroom 2',
      reportedBy: 'Lisa Park',
      assignedTo: 'Tom Rodriguez',
      createdAt: '2024-08-17T11:20:00Z',
      updatedAt: '2024-08-18T09:30:00Z',
      estimatedCompletion: '2024-08-18T09:30:00Z',
      images: ['leak-before.jpg', 'leak-after.jpg'],
      comments: [
        { user: 'Tom Rodriguez', message: 'Leak repaired, tested for 24 hours', time: '2024-08-18T09:30:00Z' }
      ]
    }
  ],
  
  technicians: [
    { id: 1, name: 'John Smith', specialty: 'HVAC', status: 'available', currentTask: null },
    { id: 2, name: 'Mike Wilson', specialty: 'Elevator', status: 'busy', currentTask: 'MR-002' },
    { id: 3, name: 'Tom Rodriguez', specialty: 'Plumbing', status: 'available', currentTask: null },
    { id: 4, name: 'Sarah Davis', specialty: 'Electrical', status: 'available', currentTask: null }
  ],
  
  categories: ['HVAC', 'Electrical', 'Plumbing', 'Elevator', 'Security', 'Cleaning', 'General']
})

export default function InteractiveMaintenanceManagement() {
  const [data, setData] = useState(generateMaintenanceData())
  const [selectedRequest, setSelectedRequest] = useState(null)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [filterStatus, setFilterStatus] = useState('all')
  const [filterPriority, setFilterPriority] = useState('all')
  const [searchTerm, setSearchTerm] = useState('')
  const [newRequest, setNewRequest] = useState({
    title: '',
    description: '',
    category: '',
    priority: 'medium',
    location: '',
    reportedBy: 'Current User'
  })

  const statusColors = {
    pending: 'warning',
    in_progress: 'active',
    scheduled: 'pending',
    completed: 'success',
    cancelled: 'error'
  }

  const priorityColors = {
    low: 'success',
    medium: 'warning',
    high: 'warning',
    urgent: 'error'
  }

  const filteredRequests = data.requests.filter(request => {
    const matchesStatus = filterStatus === 'all' || request.status === filterStatus
    const matchesPriority = filterPriority === 'all' || request.priority === filterPriority
    const matchesSearch = searchTerm === '' || 
      request.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
      request.description.toLowerCase().includes(searchTerm.toLowerCase()) ||
      request.location.toLowerCase().includes(searchTerm.toLowerCase())
    
    return matchesStatus && matchesPriority && matchesSearch
  })

  const handleCreateRequest = () => {
    if (newRequest.title && newRequest.description && newRequest.category) {
      const request = {
        id: `MR-${String(data.requests.length + 1).padStart(3, '0')}`,
        ...newRequest,
        status: 'pending',
        assignedTo: null,
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
        estimatedCompletion: null,
        images: [],
        comments: []
      }
      
      setData(prev => ({
        ...prev,
        requests: [request, ...prev.requests]
      }))
      
      setNewRequest({
        title: '',
        description: '',
        category: '',
        priority: 'medium',
        location: '',
        reportedBy: 'Current User'
      })
      setShowCreateModal(false)
    }
  }

  const handleAssignTechnician = (requestId, technicianId) => {
    const technician = data.technicians.find(t => t.id === technicianId)
    if (technician) {
      setData(prev => ({
        ...prev,
        requests: prev.requests.map(req => 
          req.id === requestId 
            ? { ...req, assignedTo: technician.name, status: 'in_progress', updatedAt: new Date().toISOString() }
            : req
        ),
        technicians: prev.technicians.map(tech =>
          tech.id === technicianId
            ? { ...tech, status: 'busy', currentTask: requestId }
            : tech
        )
      }))
    }
  }

  const handleCompleteRequest = (requestId) => {
    setData(prev => ({
      ...prev,
      requests: prev.requests.map(req => 
        req.id === requestId 
          ? { ...req, status: 'completed', updatedAt: new Date().toISOString() }
          : req
      ),
      technicians: prev.technicians.map(tech =>
        tech.currentTask === requestId
          ? { ...tech, status: 'available', currentTask: null }
          : tech
      )
    }))
  }

  const handleAddComment = (requestId, comment) => {
    if (comment.trim()) {
      setData(prev => ({
        ...prev,
        requests: prev.requests.map(req => 
          req.id === requestId 
            ? { 
                ...req, 
                comments: [...req.comments, {
                  user: 'Current User',
                  message: comment,
                  time: new Date().toISOString()
                }],
                updatedAt: new Date().toISOString()
              }
            : req
        )
      }))
    }
  }

  const getStatusCounts = () => {
    return {
      total: data.requests.length,
      pending: data.requests.filter(r => r.status === 'pending').length,
      in_progress: data.requests.filter(r => r.status === 'in_progress').length,
      completed: data.requests.filter(r => r.status === 'completed').length,
      urgent: data.requests.filter(r => r.priority === 'urgent').length
    }
  }

  const statusCounts = getStatusCounts()

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Maintenance Management</h1>
          <p className="text-gray-500 mt-1">Track and manage building maintenance requests</p>
        </div>
        
        <PremiumButton
          variant="primary"
          icon={Plus}
          onClick={() => setShowCreateModal(true)}
        >
          Create Request
        </PremiumButton>
      </div>

      {/* Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        <MetricCard
          title="Total Requests"
          value={statusCounts.total}
          icon={FileText}
          variant="default"
        />
        <MetricCard
          title="Pending"
          value={statusCounts.pending}
          icon={Clock}
          variant="warning"
        />
        <MetricCard
          title="In Progress"
          value={statusCounts.in_progress}
          icon={Wrench}
          variant="default"
        />
        <MetricCard
          title="Completed"
          value={statusCounts.completed}
          icon={CheckCircle}
          variant="success"
        />
        <MetricCard
          title="Urgent"
          value={statusCounts.urgent}
          icon={AlertTriangle}
          variant="danger"
        />
      </div>

      {/* Filters and Search */}
      <PremiumCard>
        <PremiumCardContent>
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 h-4 w-4" />
                <input
                  type="text"
                  placeholder="Search requests..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>
            
            <select
              value={filterStatus}
              onChange={(e) => setFilterStatus(e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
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
              className="border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="all">All Priority</option>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="urgent">Urgent</option>
            </select>
          </div>
        </PremiumCardContent>
      </PremiumCard>

      {/* Requests List */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Requests */}
        <div className="lg:col-span-2 space-y-4">
          {filteredRequests.map((request) => (
            <PremiumCard 
              key={request.id} 
              variant="elevated" 
              className="cursor-pointer"
              onClick={() => setSelectedRequest(request)}
            >
              <PremiumCardContent>
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-2">
                      <span className="text-sm font-mono text-gray-500">{request.id}</span>
                      <StatusBadge status={statusColors[request.status]} label={request.status.replace('_', ' ')} />
                      <StatusBadge status={priorityColors[request.priority]} label={request.priority} />
                    </div>
                    
                    <h3 className="text-lg font-semibold text-gray-900 mb-2">{request.title}</h3>
                    <p className="text-gray-600 text-sm mb-3 line-clamp-2">{request.description}</p>
                    
                    <div className="flex items-center gap-4 text-sm text-gray-500">
                      <div className="flex items-center gap-1">
                        <MapPin className="h-4 w-4" />
                        <span>{request.location}</span>
                      </div>
                      <div className="flex items-center gap-1">
                        <User className="h-4 w-4" />
                        <span>{request.assignedTo || 'Unassigned'}</span>
                      </div>
                      <div className="flex items-center gap-1">
                        <Clock className="h-4 w-4" />
                        <span>{new Date(request.createdAt).toLocaleDateString()}</span>
                      </div>
                    </div>
                  </div>
                  
                  <div className="flex items-center gap-2 ml-4">
                    {request.images.length > 0 && (
                      <Camera className="h-4 w-4 text-gray-400" />
                    )}
                    {request.comments.length > 0 && (
                      <div className="flex items-center gap-1">
                        <MessageSquare className="h-4 w-4 text-gray-400" />
                        <span className="text-xs text-gray-500">{request.comments.length}</span>
                      </div>
                    )}
                  </div>
                </div>
              </PremiumCardContent>
            </PremiumCard>
          ))}
        </div>

        {/* Technicians Panel */}
        <div className="space-y-6">
          <PremiumCard variant="elevated">
            <PremiumCardHeader>
              <PremiumCardTitle>Available Technicians</PremiumCardTitle>
            </PremiumCardHeader>
            <PremiumCardContent>
              <div className="space-y-3">
                {data.technicians.map((tech) => (
                  <div key={tech.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                    <div>
                      <p className="font-medium text-gray-900">{tech.name}</p>
                      <p className="text-sm text-gray-500">{tech.specialty}</p>
                    </div>
                    <StatusIndicator 
                      status={tech.status === 'available' ? 'active' : 'warning'} 
                      label={tech.status}
                      size="sm"
                    />
                  </div>
                ))}
              </div>
            </PremiumCardContent>
          </PremiumCard>

          {selectedRequest && (
            <PremiumCard variant="elevated">
              <PremiumCardHeader>
                <PremiumCardTitle>Request Details</PremiumCardTitle>
              </PremiumCardHeader>
              <PremiumCardContent>
                <div className="space-y-4">
                  <div>
                    <h4 className="font-medium text-gray-900">{selectedRequest.title}</h4>
                    <p className="text-sm text-gray-600 mt-1">{selectedRequest.description}</p>
                  </div>
                  
                  <div className="space-y-2 text-sm">
                    <div className="flex justify-between">
                      <span className="text-gray-500">Status:</span>
                      <StatusBadge status={statusColors[selectedRequest.status]} label={selectedRequest.status.replace('_', ' ')} size="sm" />
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Priority:</span>
                      <StatusBadge status={priorityColors[selectedRequest.priority]} label={selectedRequest.priority} size="sm" />
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Category:</span>
                      <span className="font-medium">{selectedRequest.category}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Assigned:</span>
                      <span className="font-medium">{selectedRequest.assignedTo || 'Unassigned'}</span>
                    </div>
                  </div>
                  
                  <div className="space-y-2">
                    {!selectedRequest.assignedTo && (
                      <select
                        onChange={(e) => handleAssignTechnician(selectedRequest.id, parseInt(e.target.value))}
                        className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                      >
                        <option value="">Assign Technician</option>
                        {data.technicians.filter(t => t.status === 'available').map(tech => (
                          <option key={tech.id} value={tech.id}>{tech.name} ({tech.specialty})</option>
                        ))}
                      </select>
                    )}
                    
                    {selectedRequest.status === 'in_progress' && (
                      <PremiumButton
                        variant="success"
                        size="sm"
                        className="w-full"
                        icon={CheckCircle}
                        onClick={() => handleCompleteRequest(selectedRequest.id)}
                      >
                        Mark Complete
                      </PremiumButton>
                    )}
                  </div>
                  
                  {selectedRequest.comments.length > 0 && (
                    <div>
                      <h5 className="font-medium text-gray-900 mb-2">Comments</h5>
                      <div className="space-y-2 max-h-32 overflow-y-auto">
                        {selectedRequest.comments.map((comment, index) => (
                          <div key={index} className="text-sm bg-gray-50 p-2 rounded">
                            <p className="text-gray-900">{comment.message}</p>
                            <p className="text-gray-500 text-xs mt-1">{comment.user} • {new Date(comment.time).toLocaleString()}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </PremiumCardContent>
            </PremiumCard>
          )}
        </div>
      </div>

      {/* Create Request Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <PremiumCard className="w-full max-w-2xl mx-4 max-h-[90vh] overflow-y-auto">
            <PremiumCardHeader>
              <PremiumCardTitle>Create Maintenance Request</PremiumCardTitle>
            </PremiumCardHeader>
            <PremiumCardContent>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Title</label>
                  <input
                    type="text"
                    value={newRequest.title}
                    onChange={(e) => setNewRequest({...newRequest, title: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    placeholder="Brief description of the issue"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
                  <textarea
                    value={newRequest.description}
                    onChange={(e) => setNewRequest({...newRequest, description: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    rows="4"
                    placeholder="Detailed description of the maintenance issue"
                  />
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Category</label>
                    <select
                      value={newRequest.category}
                      onChange={(e) => setNewRequest({...newRequest, category: e.target.value})}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    >
                      <option value="">Select category</option>
                      {data.categories.map(cat => (
                        <option key={cat} value={cat}>{cat}</option>
                      ))}
                    </select>
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Priority</label>
                    <select
                      value={newRequest.priority}
                      onChange={(e) => setNewRequest({...newRequest, priority: e.target.value})}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    >
                      <option value="low">Low</option>
                      <option value="medium">Medium</option>
                      <option value="high">High</option>
                      <option value="urgent">Urgent</option>
                    </select>
                  </div>
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Location</label>
                  <input
                    type="text"
                    value={newRequest.location}
                    onChange={(e) => setNewRequest({...newRequest, location: e.target.value})}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                    placeholder="Floor, room, or specific location"
                  />
                </div>
              </div>
              
              <div className="flex gap-3 mt-6">
                <PremiumButton
                  variant="outline"
                  className="flex-1"
                  onClick={() => setShowCreateModal(false)}
                >
                  Cancel
                </PremiumButton>
                <PremiumButton
                  variant="primary"
                  className="flex-1"
                  onClick={handleCreateRequest}
                >
                  Create Request
                </PremiumButton>
              </div>
            </PremiumCardContent>
          </PremiumCard>
        </div>
      )}
    </div>
  )
}

