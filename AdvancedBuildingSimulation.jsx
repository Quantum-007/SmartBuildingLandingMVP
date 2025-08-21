import React, { useState, useEffect, useRef, useMemo } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { OrbitControls, Text, Box, Plane, Sphere, Environment, PerspectiveCamera, useTexture } from '@react-three/drei';
import * as THREE from 'three';
import { 
  Building, Zap, Thermometer, Droplets, Wind, Users, 
  Camera, Shield, Wifi, Battery, Activity, AlertTriangle,
  Play, Pause, RotateCcw, Maximize, Settings, Eye,
  ChevronUp, ChevronDown, ChevronLeft, ChevronRight
} from 'lucide-react';

// Building Structure Component
function BuildingStructure({ buildingData, viewMode, selectedFloor }) {
  const meshRef = useRef();
  
  useFrame((state) => {
    if (meshRef.current) {
      meshRef.current.rotation.y = Math.sin(state.clock.elapsedTime * 0.1) * 0.02;
    }
  });

  const floors = useMemo(() => {
    return Array.from({ length: buildingData.floors }, (_, i) => ({
      id: i,
      height: i * 4,
      occupancy: Math.random() * 100,
      temperature: 68 + Math.random() * 8,
      energy: Math.random() * 50,
      active: i === selectedFloor
    }));
  }, [buildingData.floors, selectedFloor]);

  const getFloorColor = (floor, mode) => {
    switch (mode) {
      case 'occupancy':
        const occupancyIntensity = floor.occupancy / 100;
        return new THREE.Color().setHSL(0.3 - occupancyIntensity * 0.3, 0.8, 0.5);
      case 'energy':
        const energyIntensity = floor.energy / 50;
        return new THREE.Color().setHSL(0.1, 0.9, 0.3 + energyIntensity * 0.4);
      case 'temperature':
        const tempNormalized = (floor.temperature - 68) / 8;
        return new THREE.Color().setHSL(0.7 - tempNormalized * 0.7, 0.8, 0.5);
      default:
        return floor.active ? new THREE.Color('#3b82f6') : new THREE.Color('#64748b');
    }
  };

  return (
    <group ref={meshRef}>
      {floors.map((floor) => (
        <group key={floor.id} position={[0, floor.height, 0]}>
          {/* Floor Structure */}
          <Box
            args={[20, 0.5, 15]}
            position={[0, 0, 0]}
          >
            <meshStandardMaterial
              color={getFloorColor(floor, viewMode)}
              transparent
              opacity={floor.active ? 0.9 : 0.7}
              emissive={getFloorColor(floor, viewMode)}
              emissiveIntensity={floor.active ? 0.2 : 0.1}
            />
          </Box>
          
          {/* Floor Walls */}
          <Box
            args={[20, 3.5, 0.2]}
            position={[0, 1.75, 7.4]}
          >
            <meshStandardMaterial
              color="#e2e8f0"
              transparent
              opacity={0.8}
            />
          </Box>
          <Box
            args={[20, 3.5, 0.2]}
            position={[0, 1.75, -7.4]}
          >
            <meshStandardMaterial
              color="#e2e8f0"
              transparent
              opacity={0.8}
            />
          </Box>
          <Box
            args={[0.2, 3.5, 15]}
            position={[9.9, 1.75, 0]}
          >
            <meshStandardMaterial
              color="#e2e8f0"
              transparent
              opacity={0.8}
            />
          </Box>
          <Box
            args={[0.2, 3.5, 15]}
            position={[-9.9, 1.75, 0]}
          >
            <meshStandardMaterial
              color="#e2e8f0"
              transparent
              opacity={0.8}
            />
          </Box>

          {/* Floor Label */}
          {floor.active && (
            <Text
              position={[0, 5, 0]}
              fontSize={1}
              color="#ffffff"
              anchorX="center"
              anchorY="middle"
            >
              Floor {floor.id + 1}
            </Text>
          )}

          {/* Sensors and IoT Devices */}
          {viewMode === 'sensors' && (
            <>
              <Sphere args={[0.2]} position={[8, 2, 6]}>
                <meshStandardMaterial color="#10b981" emissive="#10b981" emissiveIntensity={0.5} />
              </Sphere>
              <Sphere args={[0.2]} position={[-8, 2, -6]}>
                <meshStandardMaterial color="#f59e0b" emissive="#f59e0b" emissiveIntensity={0.5} />
              </Sphere>
              <Sphere args={[0.2]} position={[0, 2, 0]}>
                <meshStandardMaterial color="#3b82f6" emissive="#3b82f6" emissiveIntensity={0.5} />
              </Sphere>
            </>
          )}
        </group>
      ))}
    </group>
  );
}

// Animated Particles for Energy Flow
function EnergyParticles({ viewMode }) {
  const particlesRef = useRef();
  const particleCount = 100;
  
  const positions = useMemo(() => {
    const positions = new Float32Array(particleCount * 3);
    for (let i = 0; i < particleCount; i++) {
      positions[i * 3] = (Math.random() - 0.5) * 40;
      positions[i * 3 + 1] = Math.random() * 100;
      positions[i * 3 + 2] = (Math.random() - 0.5) * 30;
    }
    return positions;
  }, []);

  useFrame((state) => {
    if (particlesRef.current && viewMode === 'energy') {
      const positions = particlesRef.current.geometry.attributes.position.array;
      for (let i = 0; i < particleCount; i++) {
        positions[i * 3 + 1] += 0.1;
        if (positions[i * 3 + 1] > 100) {
          positions[i * 3 + 1] = 0;
        }
      }
      particlesRef.current.geometry.attributes.position.needsUpdate = true;
    }
  });

  if (viewMode !== 'energy') return null;

  return (
    <points ref={particlesRef}>
      <bufferGeometry>
        <bufferAttribute
          attach="attributes-position"
          count={particleCount}
          array={positions}
          itemSize={3}
        />
      </bufferGeometry>
      <pointsMaterial
        size={0.3}
        color="#fbbf24"
        transparent
        opacity={0.8}
        sizeAttenuation
      />
    </points>
  );
}

// Camera Controls Component
function CameraController({ selectedFloor, buildingData }) {
  const { camera } = useThree();
  
  useEffect(() => {
    if (selectedFloor !== null) {
      const targetY = selectedFloor * 4 + 10;
      camera.position.set(30, targetY, 30);
      camera.lookAt(0, targetY - 5, 0);
    }
  }, [selectedFloor, camera]);

  return null;
}

// Main Advanced Building Simulation Component
export default function AdvancedBuildingSimulation({ className = "" }) {
  const [viewMode, setViewMode] = useState('overview');
  const [selectedFloor, setSelectedFloor] = useState(0);
  const [isPlaying, setIsPlaying] = useState(true);
  const [buildingData, setBuildingData] = useState({
    floors: 25,
    totalUnits: 500,
    occupancy: 94.2,
    energyConsumption: 4.8,
    temperature: 72,
    alerts: 2
  });

  const [realTimeData, setRealTimeData] = useState({
    energyFlow: 4.8,
    waterUsage: 2.3,
    hvacStatus: 'optimal',
    securityStatus: 'secure',
    elevatorStatus: 'operational'
  });

  // Simulate real-time data updates
  useEffect(() => {
    if (!isPlaying) return;
    
    const interval = setInterval(() => {
      setRealTimeData(prev => ({
        ...prev,
        energyFlow: 4.8 + (Math.random() - 0.5) * 0.5,
        waterUsage: 2.3 + (Math.random() - 0.5) * 0.3,
      }));
    }, 2000);

    return () => clearInterval(interval);
  }, [isPlaying]);

  const viewModes = [
    { id: 'overview', label: 'Overview', icon: Building, color: 'bg-blue-500' },
    { id: 'occupancy', label: 'Occupancy', icon: Users, color: 'bg-green-500' },
    { id: 'energy', label: 'Energy Flow', icon: Zap, color: 'bg-yellow-500' },
    { id: 'temperature', label: 'Climate', icon: Thermometer, color: 'bg-red-500' },
    { id: 'sensors', label: 'IoT Sensors', icon: Wifi, color: 'bg-purple-500' }
  ];

  const floorNavigation = (direction) => {
    if (direction === 'up' && selectedFloor < buildingData.floors - 1) {
      setSelectedFloor(selectedFloor + 1);
    } else if (direction === 'down' && selectedFloor > 0) {
      setSelectedFloor(selectedFloor - 1);
    }
  };

  return (
    <div className={`w-full h-screen bg-gradient-to-br from-slate-900 via-blue-900 to-slate-900 ${className}`}>
      {/* Header Controls */}
      <div className="absolute top-0 left-0 right-0 z-10 bg-black/20 backdrop-blur-md border-b border-white/10">
        <div className="flex items-center justify-between p-4">
          <div className="flex items-center gap-4">
            <h2 className="text-xl font-bold text-white">3D Building Simulation</h2>
            <div className="flex items-center gap-2">
              <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
              <span className="text-green-400 text-sm font-medium">Live Simulation</span>
            </div>
          </div>
          
          <div className="flex items-center gap-3">
            <button
              onClick={() => setIsPlaying(!isPlaying)}
              className="flex items-center gap-2 px-3 py-2 bg-white/10 hover:bg-white/20 rounded-lg text-white transition-colors"
            >
              {isPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
              {isPlaying ? 'Pause' : 'Play'}
            </button>
            <button className="p-2 bg-white/10 hover:bg-white/20 rounded-lg text-white transition-colors">
              <Settings className="w-4 h-4" />
            </button>
            <button className="p-2 bg-white/10 hover:bg-white/20 rounded-lg text-white transition-colors">
              <Maximize className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* View Mode Selector */}
      <div className="absolute top-20 left-4 z-10 bg-black/30 backdrop-blur-md rounded-xl p-3 border border-white/10">
        <h3 className="text-white font-medium mb-3">View Mode</h3>
        <div className="space-y-2">
          {viewModes.map((mode) => (
            <button
              key={mode.id}
              onClick={() => setViewMode(mode.id)}
              className={`flex items-center gap-3 w-full px-3 py-2 rounded-lg transition-all ${
                viewMode === mode.id
                  ? `${mode.color} text-white shadow-lg`
                  : 'bg-white/10 text-white/70 hover:bg-white/20'
              }`}
            >
              <mode.icon className="w-4 h-4" />
              <span className="text-sm font-medium">{mode.label}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Floor Navigation */}
      <div className="absolute top-20 right-4 z-10 bg-black/30 backdrop-blur-md rounded-xl p-3 border border-white/10">
        <h3 className="text-white font-medium mb-3">Floor Navigation</h3>
        <div className="flex flex-col items-center gap-2">
          <button
            onClick={() => floorNavigation('up')}
            disabled={selectedFloor >= buildingData.floors - 1}
            className="p-2 bg-white/10 hover:bg-white/20 disabled:opacity-50 disabled:cursor-not-allowed rounded-lg text-white transition-colors"
          >
            <ChevronUp className="w-4 h-4" />
          </button>
          
          <div className="text-center py-2">
            <div className="text-2xl font-bold text-white">{selectedFloor + 1}</div>
            <div className="text-xs text-white/70">Floor</div>
          </div>
          
          <button
            onClick={() => floorNavigation('down')}
            disabled={selectedFloor <= 0}
            className="p-2 bg-white/10 hover:bg-white/20 disabled:opacity-50 disabled:cursor-not-allowed rounded-lg text-white transition-colors"
          >
            <ChevronDown className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Real-time Stats */}
      <div className="absolute bottom-4 left-4 z-10 bg-black/30 backdrop-blur-md rounded-xl p-4 border border-white/10">
        <h3 className="text-white font-medium mb-3">Real-time Metrics</h3>
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div className="flex items-center gap-2">
            <Zap className="w-4 h-4 text-yellow-400" />
            <div>
              <div className="text-white/70">Energy</div>
              <div className="text-white font-semibold">{realTimeData.energyFlow.toFixed(1)} MW</div>
            </div>
          </div>
          
          <div className="flex items-center gap-2">
            <Droplets className="w-4 h-4 text-blue-400" />
            <div>
              <div className="text-white/70">Water</div>
              <div className="text-white font-semibold">{realTimeData.waterUsage.toFixed(1)} kL/h</div>
            </div>
          </div>
          
          <div className="flex items-center gap-2">
            <Users className="w-4 h-4 text-green-400" />
            <div>
              <div className="text-white/70">Occupancy</div>
              <div className="text-white font-semibold">{buildingData.occupancy}%</div>
            </div>
          </div>
          
          <div className="flex items-center gap-2">
            <Shield className="w-4 h-4 text-purple-400" />
            <div>
              <div className="text-white/70">Security</div>
              <div className="text-green-400 font-semibold">Secure</div>
            </div>
          </div>
        </div>
      </div>

      {/* 3D Canvas */}
      <Canvas
        camera={{ position: [30, 50, 30], fov: 60 }}
        style={{ background: 'transparent' }}
      >
        <CameraController selectedFloor={selectedFloor} buildingData={buildingData} />
        
        {/* Lighting */}
        <ambientLight intensity={0.4} />
        <directionalLight
          position={[50, 100, 50]}
          intensity={1}
          castShadow
          shadow-mapSize-width={2048}
          shadow-mapSize-height={2048}
        />
        <pointLight position={[0, 50, 0]} intensity={0.5} color="#3b82f6" />
        
        {/* Environment */}
        <Environment preset="night" />
        
        {/* Building Structure */}
        <BuildingStructure
          buildingData={buildingData}
          viewMode={viewMode}
          selectedFloor={selectedFloor}
        />
        
        {/* Energy Particles */}
        <EnergyParticles viewMode={viewMode} />
        
        {/* Ground */}
        <Plane
          args={[100, 100]}
          rotation={[-Math.PI / 2, 0, 0]}
          position={[0, -2, 0]}
        >
          <meshStandardMaterial
            color="#1e293b"
            transparent
            opacity={0.8}
          />
        </Plane>
        
        {/* Controls */}
        <OrbitControls
          enablePan={true}
          enableZoom={true}
          enableRotate={true}
          maxPolarAngle={Math.PI / 2}
          minDistance={20}
          maxDistance={200}
        />
      </Canvas>

      {/* Performance Indicator */}
      <div className="absolute bottom-4 right-4 z-10 bg-black/30 backdrop-blur-md rounded-xl p-3 border border-white/10">
        <div className="flex items-center gap-2 text-sm">
          <Activity className="w-4 h-4 text-green-400" />
          <div className="text-white/70">60 FPS</div>
          <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
        </div>
      </div>
    </div>
  );
}

