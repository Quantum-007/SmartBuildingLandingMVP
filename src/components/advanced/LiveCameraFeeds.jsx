import { useState, useEffect, useRef } from 'react'
import { PremiumCard, PremiumCardHeader, PremiumCardTitle, PremiumCardContent } from '../ui/premium-card'
import { PremiumButton } from '../ui/premium-button'
import { StatusIndicator, StatusBadge } from '../ui/status-indicator'
import { 
  Camera, 
  Play, 
  Pause, 
  Square, 
  Maximize, 
  Volume2, 
  VolumeX,
  RotateCw,
  ZoomIn,
  ZoomOut,
  Move,
  Circle,
  Download,
  AlertTriangle,
  Eye,
  EyeOff,
  Grid3X3,
  Maximize2,
  Settings,
  MapPin,
  Clock,
  Shield
} from 'lucide-react'

// Mock camera data
const generateCameraData = () => ({
  cameras: [
    {
      id: 'CAM-001',
      name: 'Main Lobby',
      location: 'Ground Floor, Main Entrance',
      status: 'online',
      recording: true,
      resolution: '4K',
      fps: 30,
      lastMotion: '2024-08-20T14:30:00Z',
      alerts: 2,
      thumbnail: '/api/placeholder/320/240',
      stream: '/api/camera/stream/001'
    },
    {
      id: 'CAM-002',
      name: 'Parking Garage',
      location: 'Level B1, Section A',
      status: 'online',
      recording: true,
      resolution: '1080p',
      fps: 25,
      lastMotion: '2024-08-20T14:25:00Z',
      alerts: 0,
      thumbnail: '/api/placeholder/320/240',
      stream: '/api/camera/stream/002'
    },
    {
      id: 'CAM-003',
      name: 'Elevator Bank A',
      location: 'Floor 1-25, Tower A',
      status: 'online',
      recording: false,
      resolution: '1080p',
      fps: 30,
      lastMotion: '2024-08-20T14:28:00Z',
      alerts: 1,
      thumbnail: '/api/placeholder/320/240',
      stream: '/api/camera/stream/003'
    },
    {
      id: 'CAM-004',
      name: 'Rooftop Access',
      location: 'Floor 25, Tower A',
      status: 'offline',
      recording: false,
      resolution: '1080p',
      fps: 0,
      lastMotion: '2024-08-20T12:15:00Z',
      alerts: 5,
      thumbnail: '/api/placeholder/320/240',
      stream: null
    },
    {
      id: 'CAM-005',
      name: 'Conference Room A',
      location: 'Floor 15, Tower A',
      status: 'online',
      recording: true,
      resolution: '4K',
      fps: 30,
      lastMotion: '2024-08-20T14:32:00Z',
      alerts: 0,
      thumbnail: '/api/placeholder/320/240',
      stream: '/api/camera/stream/005'
    },
    {
      id: 'CAM-006',
      name: 'Emergency Exit',
      location: 'Floor 10, Tower B',
      status: 'online',
      recording: true,
      resolution: '1080p',
      fps: 25,
      lastMotion: '2024-08-20T13:45:00Z',
      alerts: 0,
      thumbnail: '/api/placeholder/320/240',
      stream: '/api/camera/stream/006'
    }
  ],
  
  recentEvents: [
    {
      id: 1,
      camera: 'CAM-001',
      type: 'motion',
      description: 'Motion detected in main lobby',
      timestamp: '2024-08-20T14:30:00Z',
      severity: 'low',
      thumbnail: '/api/placeholder/160/120'
    },
    {
      id: 2,
      camera: 'CAM-004',
      type: 'offline',
      description: 'Camera went offline',
      timestamp: '2024-08-20T12:15:00Z',
      severity: 'high',
      thumbnail: null
    },
    {
      id: 3,
      camera: 'CAM-003',
      type: 'motion',
      description: 'Person detected near elevator',
      timestamp: '2024-08-20T14:28:00Z',
      severity: 'medium',
      thumbnail: '/api/placeholder/160/120'
    }
  ]
})

export default function LiveCameraFeeds() {
  const [data, setData] = useState(generateCameraData())
  const [selectedCamera, setSelectedCamera] = useState(null)
  const [viewMode, setViewMode] = useState('grid') // grid, single, split
  const [isFullscreen, setIsFullscreen] = useState(false)
  const [isRecording, setIsRecording] = useState(false)
  const [volume, setVolume] = useState(50)
  const [isMuted, setIsMuted] = useState(false)
  const [showControls, setShowControls] = useState(true)
  const videoRefs = useRef({})

  // Simulate real-time updates
  useEffect(() => {
    const interval = setInterval(() => {
      setData(prev => ({
        ...prev,
        cameras: prev.cameras.map(camera => ({
          ...camera,
          lastMotion: camera.status === 'online' && Math.random() > 0.8 
            ? new Date().toISOString() 
            : camera.lastMotion,
          alerts: camera.status === 'offline' 
            ? camera.alerts + (Math.random() > 0.9 ? 1 : 0)
            : Math.max(0, camera.alerts - (Math.random() > 0.7 ? 1 : 0))
        }))
      }))
    }, 5000)

    return () => clearInterval(interval)
  }, [])

  const handleCameraSelect = (camera) => {
    setSelectedCamera(camera)
    setViewMode('single')
  }

  const handleToggleRecording = (cameraId) => {
    setData(prev => ({
      ...prev,
      cameras: prev.cameras.map(camera =>
        camera.id === cameraId
          ? { ...camera, recording: !camera.recording }
          : camera
      )
    }))
  }

  const handleFullscreen = () => {
    setIsFullscreen(!isFullscreen)
  }

  const getStatusColor = (status) => {
    switch (status) {
      case 'online': return 'active'
      case 'offline': return 'error'
      case 'maintenance': return 'warning'
      default: return 'inactive'
    }
  }

  const getSeverityColor = (severity) => {
    switch (severity) {
      case 'high': return 'error'
      case 'medium': return 'warning'
      case 'low': return 'success'
      default: return 'inactive'
    }
  }

  const onlineCameras = data.cameras.filter(cam => cam.status === 'online')
  const offlineCameras = data.cameras.filter(cam => cam.status === 'offline')
  const totalAlerts = data.cameras.reduce((sum, cam) => sum + cam.alerts, 0)

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Live Camera Feeds</h1>
          <p className="text-gray-500 mt-1">Real-time security monitoring and surveillance</p>
        </div>
        
        <div className="flex items-center gap-3">
          <div className="flex items-center bg-white border border-gray-200 rounded-lg p-1">
            <button
              onClick={() => setViewMode('grid')}
              className={`p-2 rounded-md transition-all ${
                viewMode === 'grid' ? 'bg-blue-600 text-white' : 'text-gray-600 hover:bg-gray-50'
              }`}
            >
              <Grid3X3 className="h-4 w-4" />
            </button>
            <button
              onClick={() => setViewMode('single')}
              className={`p-2 rounded-md transition-all ${
                viewMode === 'single' ? 'bg-blue-600 text-white' : 'text-gray-600 hover:bg-gray-50'
              }`}
            >
              <Maximize2 className="h-4 w-4" />
            </button>
          </div>
          
          <PremiumButton
            variant="outline"
            icon={Download}
            size="sm"
          >
            Export
          </PremiumButton>
          
          <PremiumButton
            variant="primary"
            icon={Settings}
            size="sm"
          >
            Settings
          </PremiumButton>
        </div>
      </div>

      {/* Status Overview */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <PremiumCard variant="success">
          <PremiumCardContent>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Online Cameras</p>
                <p className="text-2xl font-bold text-green-600">{onlineCameras.length}</p>
              </div>
              <Camera className="h-8 w-8 text-green-600" />
            </div>
          </PremiumCardContent>
        </PremiumCard>
        
        <PremiumCard variant="danger">
          <PremiumCardContent>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Offline Cameras</p>
                <p className="text-2xl font-bold text-red-600">{offlineCameras.length}</p>
              </div>
              <EyeOff className="h-8 w-8 text-red-600" />
            </div>
          </PremiumCardContent>
        </PremiumCard>
        
        <PremiumCard variant="warning">
          <PremiumCardContent>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Active Alerts</p>
                <p className="text-2xl font-bold text-amber-600">{totalAlerts}</p>
              </div>
              <AlertTriangle className="h-8 w-8 text-amber-600" />
            </div>
          </PremiumCardContent>
        </PremiumCard>
        
        <PremiumCard variant="default">
          <PremiumCardContent>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Recording</p>
                <p className="text-2xl font-bold text-blue-600">
                  {data.cameras.filter(cam => cam.recording).length}
                </p>
              </div>
              <Circle className="h-8 w-8 text-blue-600" />
            </div>
          </PremiumCardContent>
        </PremiumCard>
      </div>

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Camera Feeds */}
        <div className="lg:col-span-3">
          {viewMode === 'grid' && (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
              {data.cameras.map((camera) => (
                <PremiumCard 
                  key={camera.id} 
                  variant="elevated" 
                  className="cursor-pointer hover:shadow-xl transition-all duration-300"
                  onClick={() => handleCameraSelect(camera)}
                >
                  <PremiumCardContent className="p-0">
                    <div className="relative">
                      {/* Video Feed Placeholder */}
                      <div className="aspect-video bg-gray-900 rounded-t-lg relative overflow-hidden">
                        {camera.status === 'online' ? (
                          <div className="w-full h-full bg-gradient-to-br from-gray-800 to-gray-900 flex items-center justify-center">
                            <div className="text-center text-white">
                              <Camera className="h-12 w-12 mx-auto mb-2 opacity-50" />
                              <p className="text-sm opacity-75">Live Feed</p>
                              <div className="flex items-center justify-center mt-2">
                                <div className="w-2 h-2 bg-red-500 rounded-full animate-pulse mr-2"></div>
                                <span className="text-xs">REC</span>
                              </div>
                            </div>
                          </div>
                        ) : (
                          <div className="w-full h-full bg-gray-700 flex items-center justify-center">
                            <div className="text-center text-gray-400">
                              <EyeOff className="h-12 w-12 mx-auto mb-2" />
                              <p className="text-sm">Camera Offline</p>
                            </div>
                          </div>
                        )}
                        
                        {/* Status Overlay */}
                        <div className="absolute top-2 left-2">
                          <StatusIndicator 
                            status={getStatusColor(camera.status)} 
                            label={camera.status}
                            showPulse={camera.status === 'online'}
                            size="sm"
                          />
                        </div>
                        
                        {/* Recording Indicator */}
                        {camera.recording && (
                          <div className="absolute top-2 right-2 flex items-center gap-1 bg-red-600 text-white px-2 py-1 rounded text-xs">
                            <Circle className="h-3 w-3" />
                            REC
                          </div>
                        )}
                        
                        {/* Alerts Badge */}
                        {camera.alerts > 0 && (
                          <div className="absolute bottom-2 right-2">
                            <StatusBadge status="error" label={`${camera.alerts} alerts`} size="sm" />
                          </div>
                        )}
                      </div>
                      
                      {/* Camera Info */}
                      <div className="p-4">
                        <div className="flex items-center justify-between mb-2">
                          <h3 className="font-semibold text-gray-900">{camera.name}</h3>
                          <span className="text-xs text-gray-500">{camera.id}</span>
                        </div>
                        
                        <div className="flex items-center gap-1 text-sm text-gray-500 mb-2">
                          <MapPin className="h-3 w-3" />
                          <span className="truncate">{camera.location}</span>
                        </div>
                        
                        <div className="flex items-center justify-between text-xs text-gray-500">
                          <span>{camera.resolution} • {camera.fps}fps</span>
                          <span>
                            {camera.lastMotion && new Date(camera.lastMotion).toLocaleTimeString()}
                          </span>
                        </div>
                        
                        {/* Quick Controls */}
                        <div className="flex items-center justify-between mt-3 pt-3 border-t border-gray-200">
                          <div className="flex gap-2">
                            <button
                              onClick={(e) => {
                                e.stopPropagation()
                                handleToggleRecording(camera.id)
                              }}
                              className={`p-1 rounded transition-colors ${
                                camera.recording 
                                  ? 'text-red-600 hover:bg-red-50' 
                                  : 'text-gray-400 hover:bg-gray-50'
                              }`}
                            >
                              <Circle className="h-4 w-4" />
                            </button>
                            <button className="p-1 text-gray-400 hover:text-blue-600 hover:bg-blue-50 rounded transition-colors">
                              <Download className="h-4 w-4" />
                            </button>
                          </div>
                          
                          <PremiumButton
                            variant="ghost"
                            size="sm"
                            icon={Maximize}
                            onClick={(e) => {
                              e.stopPropagation()
                              handleCameraSelect(camera)
                            }}
                          >
                            View
                          </PremiumButton>
                        </div>
                      </div>
                    </div>
                  </PremiumCardContent>
                </PremiumCard>
              ))}
            </div>
          )}

          {viewMode === 'single' && selectedCamera && (
            <PremiumCard variant="elevated" className="h-full">
              <PremiumCardContent className="p-0">
                <div className="relative">
                  {/* Large Video Feed */}
                  <div className="aspect-video bg-gray-900 rounded-t-lg relative">
                    {selectedCamera.status === 'online' ? (
                      <div className="w-full h-full bg-gradient-to-br from-gray-800 to-gray-900 flex items-center justify-center">
                        <div className="text-center text-white">
                          <Camera className="h-24 w-24 mx-auto mb-4 opacity-50" />
                          <h2 className="text-2xl font-semibold mb-2">{selectedCamera.name}</h2>
                          <p className="text-lg opacity-75">Live Feed - {selectedCamera.resolution}</p>
                          <div className="flex items-center justify-center mt-4">
                            <div className="w-3 h-3 bg-red-500 rounded-full animate-pulse mr-3"></div>
                            <span className="text-lg">RECORDING</span>
                          </div>
                        </div>
                      </div>
                    ) : (
                      <div className="w-full h-full bg-gray-700 flex items-center justify-center">
                        <div className="text-center text-gray-400">
                          <EyeOff className="h-24 w-24 mx-auto mb-4" />
                          <h2 className="text-2xl font-semibold mb-2">Camera Offline</h2>
                          <p className="text-lg">Unable to connect to {selectedCamera.name}</p>
                        </div>
                      </div>
                    )}
                    
                    {/* Video Controls Overlay */}
                    {showControls && (
                      <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/80 to-transparent p-6">
                        <div className="flex items-center justify-between text-white">
                          <div className="flex items-center gap-4">
                            <button className="p-2 bg-white/20 rounded-full hover:bg-white/30 transition-colors">
                              <Play className="h-5 w-5" />
                            </button>
                            <button className="p-2 bg-white/20 rounded-full hover:bg-white/30 transition-colors">
                              <Pause className="h-5 w-5" />
                            </button>
                            <button className="p-2 bg-white/20 rounded-full hover:bg-white/30 transition-colors">
                              <Square className="h-5 w-5" />
                            </button>
                            
                            <div className="flex items-center gap-2">
                              <button 
                                onClick={() => setIsMuted(!isMuted)}
                                className="p-2 bg-white/20 rounded-full hover:bg-white/30 transition-colors"
                              >
                                {isMuted ? <VolumeX className="h-5 w-5" /> : <Volume2 className="h-5 w-5" />}
                              </button>
                              <input
                                type="range"
                                min="0"
                                max="100"
                                value={volume}
                                onChange={(e) => setVolume(e.target.value)}
                                className="w-20"
                              />
                            </div>
                          </div>
                          
                          <div className="flex items-center gap-2">
                            <button className="p-2 bg-white/20 rounded-full hover:bg-white/30 transition-colors">
                              <ZoomIn className="h-5 w-5" />
                            </button>
                            <button className="p-2 bg-white/20 rounded-full hover:bg-white/30 transition-colors">
                              <ZoomOut className="h-5 w-5" />
                            </button>
                            <button className="p-2 bg-white/20 rounded-full hover:bg-white/30 transition-colors">
                              <Move className="h-5 w-5" />
                            </button>
                            <button 
                              onClick={handleFullscreen}
                              className="p-2 bg-white/20 rounded-full hover:bg-white/30 transition-colors"
                            >
                              <Maximize className="h-5 w-5" />
                            </button>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                  
                  {/* Camera Details */}
                  <div className="p-6">
                    <div className="flex items-center justify-between mb-4">
                      <div>
                        <h2 className="text-xl font-semibold text-gray-900">{selectedCamera.name}</h2>
                        <p className="text-gray-500">{selectedCamera.location}</p>
                      </div>
                      <div className="flex items-center gap-3">
                        <StatusIndicator 
                          status={getStatusColor(selectedCamera.status)} 
                          label={selectedCamera.status}
                          showPulse={selectedCamera.status === 'online'}
                        />
                        {selectedCamera.recording && (
                          <StatusBadge status="error" label="Recording" />
                        )}
                      </div>
                    </div>
                    
                    <div className="grid grid-cols-4 gap-4 text-sm">
                      <div>
                        <span className="text-gray-500">Resolution:</span>
                        <p className="font-medium">{selectedCamera.resolution}</p>
                      </div>
                      <div>
                        <span className="text-gray-500">Frame Rate:</span>
                        <p className="font-medium">{selectedCamera.fps} fps</p>
                      </div>
                      <div>
                        <span className="text-gray-500">Last Motion:</span>
                        <p className="font-medium">
                          {selectedCamera.lastMotion && new Date(selectedCamera.lastMotion).toLocaleTimeString()}
                        </p>
                      </div>
                      <div>
                        <span className="text-gray-500">Alerts:</span>
                        <p className="font-medium">{selectedCamera.alerts}</p>
                      </div>
                    </div>
                  </div>
                </div>
              </PremiumCardContent>
            </PremiumCard>
          )}
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Recent Events */}
          <PremiumCard variant="elevated">
            <PremiumCardHeader>
              <PremiumCardTitle>Recent Events</PremiumCardTitle>
            </PremiumCardHeader>
            <PremiumCardContent>
              <div className="space-y-3">
                {data.recentEvents.map((event) => (
                  <div key={event.id} className="flex items-start gap-3 p-3 bg-gray-50 rounded-lg">
                    <div className="flex-shrink-0">
                      {event.thumbnail ? (
                        <div className="w-12 h-9 bg-gray-200 rounded"></div>
                      ) : (
                        <div className="w-12 h-9 bg-gray-300 rounded flex items-center justify-center">
                          <AlertTriangle className="h-4 w-4 text-gray-500" />
                        </div>
                      )}
                    </div>
                    
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between mb-1">
                        <p className="text-sm font-medium text-gray-900 truncate">
                          {event.description}
                        </p>
                        <StatusBadge status={getSeverityColor(event.severity)} size="sm" />
                      </div>
                      <div className="flex items-center justify-between text-xs text-gray-500">
                        <span>{event.camera}</span>
                        <span>{new Date(event.timestamp).toLocaleTimeString()}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </PremiumCardContent>
          </PremiumCard>

          {/* Camera List */}
          <PremiumCard variant="elevated">
            <PremiumCardHeader>
              <PremiumCardTitle>All Cameras</PremiumCardTitle>
            </PremiumCardHeader>
            <PremiumCardContent>
              <div className="space-y-2">
                {data.cameras.map((camera) => (
                  <div 
                    key={camera.id}
                    onClick={() => handleCameraSelect(camera)}
                    className={`flex items-center justify-between p-2 rounded-lg cursor-pointer transition-colors ${
                      selectedCamera?.id === camera.id 
                        ? 'bg-blue-50 border border-blue-200' 
                        : 'hover:bg-gray-50'
                    }`}
                  >
                    <div className="flex items-center gap-2">
                      <StatusIndicator 
                        status={getStatusColor(camera.status)} 
                        size="sm"
                        showPulse={camera.status === 'online'}
                      />
                      <div>
                        <p className="text-sm font-medium text-gray-900">{camera.name}</p>
                        <p className="text-xs text-gray-500">{camera.id}</p>
                      </div>
                    </div>
                    
                    <div className="flex items-center gap-1">
                      {camera.recording && (
                        <Circle className="h-3 w-3 text-red-500" />
                      )}
                      {camera.alerts > 0 && (
                        <span className="bg-red-100 text-red-600 text-xs px-1 rounded">
                          {camera.alerts}
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </PremiumCardContent>
          </PremiumCard>
        </div>
      </div>
    </div>
  )
}

