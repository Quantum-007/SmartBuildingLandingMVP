import React, { useRef, useEffect, useState, useMemo } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { OrbitControls, Text, Box, Sphere, Plane, useTexture, Environment, PerspectiveCamera, Html } from '@react-three/drei';
import * as THREE from 'three';
import { Building, Zap, Thermometer, Users, Shield, Activity, TrendingUp, AlertTriangle } from 'lucide-react';

// Building Floor Component
function BuildingFloor({ position, floorNumber, occupancy, temperature, energyUsage, alerts = [] }) {
  const meshRef = useRef();
  const [hovered, setHovered] = useState(false);
  const [selected, setSelected] = useState(false);

  // Color based on occupancy and alerts
  const getFloorColor = () => {
    if (alerts.length > 0) return '#ef4444'; // Red for alerts
    if (occupancy > 80) return '#f59e0b'; // Amber for high occupancy
    if (occupancy > 60) return '#10b981'; // Green for normal
    return '#6b7280'; // Gray for low occupancy
  };

  useFrame((state) => {
    if (meshRef.current) {
      meshRef.current.rotation.y = Math.sin(state.clock.elapsedTime * 0.5) * 0.01;
      meshRef.current.position.y = position[1] + Math.sin(state.clock.elapsedTime * 2 + floorNumber) * 0.02;
    }
  });

  return (
    <group position={position}>
      {/* Main floor structure */}
      <Box
        ref={meshRef}
        args={[8, 0.3, 6]}
        position={[0, 0, 0]}
        onPointerEnter={() => setHovered(true)}
        onPointerLeave={() => setHovered(false)}
        onClick={() => setSelected(!selected)}
      >
        <meshStandardMaterial
          color={getFloorColor()}
          transparent
          opacity={hovered ? 0.9 : 0.7}
          emissive={getFloorColor()}
          emissiveIntensity={hovered ? 0.2 : 0.1}
        />
      </Box>

      {/* Glass windows */}
      {[...Array(6)].map((_, i) => (
        <Box
          key={`window-${i}`}
          args={[1, 2.5, 0.1]}
          position={[-3 + i * 1.2, 1.5, 3.1]}
        >
          <meshStandardMaterial
            color="#87ceeb"
            transparent
            opacity={0.3}
            roughness={0}
            metalness={0.1}
          />
        </Box>
      ))}

      {/* Floor number display */}
      <Text
        position={[0, 1, 3.2]}
        fontSize={0.5}
        color="#ffffff"
        anchorX="center"
        anchorY="middle"
      >
        {floorNumber}
      </Text>

      {/* Data visualization overlay */}
      {(hovered || selected) && (
        <Html position={[4, 2, 0]} distanceFactor={10}>
          <div className="bg-black/80 text-white p-3 rounded-lg text-sm min-w-48 backdrop-blur-sm border border-white/20">
            <div className="font-semibold mb-2">Floor {floorNumber}</div>
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <Users className="w-3 h-3 text-blue-400" />
                <span>Occupancy: {occupancy}%</span>
              </div>
              <div className="flex items-center gap-2">
                <Thermometer className="w-3 h-3 text-green-400" />
                <span>Temp: {temperature}°F</span>
              </div>
              <div className="flex items-center gap-2">
                <Zap className="w-3 h-3 text-yellow-400" />
                <span>Energy: {energyUsage}kW</span>
              </div>
              {alerts.length > 0 && (
                <div className="flex items-center gap-2 text-red-400">
                  <AlertTriangle className="w-3 h-3" />
                  <span>{alerts.length} Alert{alerts.length > 1 ? 's' : ''}</span>
                </div>
              )}
            </div>
          </div>
        </Html>
      )}

      {/* Energy flow visualization */}
      <Sphere args={[0.1]} position={[0, 3, 0]}>
        <meshStandardMaterial
          color="#10b981"
          emissive="#10b981"
          emissiveIntensity={0.5}
        />
      </Sphere>
    </group>
  );
}

// Energy Flow Particles
function EnergyParticles({ buildingHeight }) {
  const particlesRef = useRef();
  const particleCount = 50;

  const particles = useMemo(() => {
    const temp = [];
    for (let i = 0; i < particleCount; i++) {
      temp.push({
        position: [
          (Math.random() - 0.5) * 20,
          Math.random() * buildingHeight,
          (Math.random() - 0.5) * 20
        ],
        velocity: [
          (Math.random() - 0.5) * 0.02,
          Math.random() * 0.05 + 0.01,
          (Math.random() - 0.5) * 0.02
        ],
        color: Math.random() > 0.5 ? '#10b981' : '#3b82f6'
      });
    }
    return temp;
  }, [buildingHeight]);

  useFrame(() => {
    particles.forEach((particle, i) => {
      particle.position[1] += particle.velocity[1];
      particle.position[0] += particle.velocity[0];
      particle.position[2] += particle.velocity[2];

      if (particle.position[1] > buildingHeight + 5) {
        particle.position[1] = -2;
        particle.position[0] = (Math.random() - 0.5) * 20;
        particle.position[2] = (Math.random() - 0.5) * 20;
      }
    });
  });

  return (
    <group ref={particlesRef}>
      {particles.map((particle, i) => (
        <Sphere key={i} args={[0.05]} position={particle.position}>
          <meshStandardMaterial
            color={particle.color}
            emissive={particle.color}
            emissiveIntensity={0.8}
          />
        </Sphere>
      ))}
    </group>
  );
}

// Main Building Component
function Building3D({ buildingData }) {
  const groupRef = useRef();
  const [selectedFloor, setSelectedFloor] = useState(null);

  useFrame((state) => {
    if (groupRef.current) {
      groupRef.current.rotation.y = Math.sin(state.clock.elapsedTime * 0.1) * 0.05;
    }
  });

  return (
    <group ref={groupRef}>
      {/* Building floors */}
      {buildingData.floors.map((floor, index) => (
        <BuildingFloor
          key={floor.id}
          position={[0, index * 3.5, 0]}
          floorNumber={floor.number}
          occupancy={floor.occupancy}
          temperature={floor.temperature}
          energyUsage={floor.energyUsage}
          alerts={floor.alerts}
        />
      ))}

      {/* Rooftop solar panels */}
      <group position={[0, buildingData.floors.length * 3.5 + 1, 0]}>
        {[...Array(8)].map((_, i) => (
          <Box
            key={`solar-${i}`}
            args={[1.5, 0.1, 3]}
            position={[-3 + (i % 4) * 2, 0, -1.5 + Math.floor(i / 4) * 3]}
          >
            <meshStandardMaterial
              color="#1e3a8a"
              metalness={0.8}
              roughness={0.2}
            />
          </Box>
        ))}
      </group>

      {/* Energy flow particles */}
      <EnergyParticles buildingHeight={buildingData.floors.length * 3.5} />

      {/* Ground plane */}
      <Plane args={[30, 30]} rotation={[-Math.PI / 2, 0, 0]} position={[0, -2, 0]}>
        <meshStandardMaterial color="#2d3748" />
      </Plane>

      {/* Ambient lighting effects */}
      <pointLight position={[10, 20, 10]} intensity={0.5} color="#ffffff" />
      <pointLight position={[-10, 20, -10]} intensity={0.3} color="#3b82f6" />
      <ambientLight intensity={0.2} />
    </group>
  );
}

// Control Panel Component
function ControlPanel({ buildingData, onFloorSelect, onViewChange }) {
  return (
    <div className="absolute top-4 left-4 bg-black/80 backdrop-blur-sm text-white p-4 rounded-lg border border-white/20 min-w-64">
      <h3 className="font-semibold mb-3 flex items-center gap-2">
        <Building className="w-4 h-4" />
        Building Control
      </h3>
      
      <div className="space-y-3">
        <div>
          <label className="text-sm text-gray-300">View Mode</label>
          <select 
            className="w-full mt-1 bg-gray-800 border border-gray-600 rounded px-2 py-1 text-sm"
            onChange={(e) => onViewChange(e.target.value)}
          >
            <option value="overview">Overview</option>
            <option value="energy">Energy Flow</option>
            <option value="occupancy">Occupancy</option>
            <option value="security">Security</option>
          </select>
        </div>

        <div>
          <label className="text-sm text-gray-300">Building Stats</label>
          <div className="mt-1 space-y-1 text-xs">
            <div className="flex justify-between">
              <span>Total Floors:</span>
              <span className="text-blue-400">{buildingData.floors.length}</span>
            </div>
            <div className="flex justify-between">
              <span>Avg Occupancy:</span>
              <span className="text-green-400">
                {Math.round(buildingData.floors.reduce((acc, f) => acc + f.occupancy, 0) / buildingData.floors.length)}%
              </span>
            </div>
            <div className="flex justify-between">
              <span>Total Energy:</span>
              <span className="text-yellow-400">
                {buildingData.floors.reduce((acc, f) => acc + f.energyUsage, 0)}kW
              </span>
            </div>
            <div className="flex justify-between">
              <span>Active Alerts:</span>
              <span className="text-red-400">
                {buildingData.floors.reduce((acc, f) => acc + f.alerts.length, 0)}
              </span>
            </div>
          </div>
        </div>

        <div>
          <label className="text-sm text-gray-300">Quick Actions</label>
          <div className="mt-1 grid grid-cols-2 gap-1">
            <button className="bg-blue-600 hover:bg-blue-700 px-2 py-1 rounded text-xs transition-colors">
              Energy Report
            </button>
            <button className="bg-green-600 hover:bg-green-700 px-2 py-1 rounded text-xs transition-colors">
              Optimize
            </button>
            <button className="bg-purple-600 hover:bg-purple-700 px-2 py-1 rounded text-xs transition-colors">
              Schedule
            </button>
            <button className="bg-orange-600 hover:bg-orange-700 px-2 py-1 rounded text-xs transition-colors">
              Alerts
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

// Main Building Visualization Component
export default function BuildingVisualization({ className = "" }) {
  const [viewMode, setViewMode] = useState('overview');
  const [selectedFloor, setSelectedFloor] = useState(null);

  // Mock building data - in real app, this would come from API
  const buildingData = {
    id: 'tower-a',
    name: 'QuantumEstate Tower A',
    floors: [
      { id: 1, number: 1, occupancy: 85, temperature: 72, energyUsage: 45, alerts: [] },
      { id: 2, number: 2, occupancy: 92, temperature: 71, energyUsage: 52, alerts: [] },
      { id: 3, number: 3, occupancy: 78, temperature: 73, energyUsage: 38, alerts: ['HVAC'] },
      { id: 4, number: 4, occupancy: 95, temperature: 70, energyUsage: 58, alerts: [] },
      { id: 5, number: 5, occupancy: 67, temperature: 74, energyUsage: 35, alerts: [] },
      { id: 6, number: 6, occupancy: 88, temperature: 72, energyUsage: 48, alerts: [] },
      { id: 7, number: 7, occupancy: 91, temperature: 71, energyUsage: 55, alerts: [] },
      { id: 8, number: 8, occupancy: 73, temperature: 73, energyUsage: 42, alerts: ['Lighting'] },
      { id: 9, number: 9, occupancy: 86, temperature: 72, energyUsage: 47, alerts: [] },
      { id: 10, number: 10, occupancy: 94, temperature: 70, energyUsage: 61, alerts: [] },
    ]
  };

  return (
    <div className={`relative w-full h-full bg-gradient-to-br from-slate-900 via-blue-900 to-slate-900 ${className}`}>
      {/* 3D Canvas */}
      <Canvas
        camera={{ position: [15, 20, 15], fov: 60 }}
        gl={{ antialias: true, alpha: true }}
        style={{ background: 'transparent' }}
      >
        <PerspectiveCamera makeDefault position={[15, 20, 15]} />
        <OrbitControls 
          enablePan={true}
          enableZoom={true}
          enableRotate={true}
          minDistance={10}
          maxDistance={50}
          minPolarAngle={0}
          maxPolarAngle={Math.PI / 2}
        />
        
        <Building3D buildingData={buildingData} />
        
        <Environment preset="night" />
        
        {/* Enhanced lighting */}
        <directionalLight
          position={[10, 20, 5]}
          intensity={0.5}
          castShadow
          shadow-mapSize-width={2048}
          shadow-mapSize-height={2048}
        />
        <hemisphereLight args={['#87ceeb', '#1e3a8a', 0.3]} />
      </Canvas>

      {/* Control Panel */}
      <ControlPanel 
        buildingData={buildingData}
        onFloorSelect={setSelectedFloor}
        onViewChange={setViewMode}
      />

      {/* Performance Stats */}
      <div className="absolute top-4 right-4 bg-black/80 backdrop-blur-sm text-white p-3 rounded-lg border border-white/20">
        <div className="text-xs space-y-1">
          <div className="flex items-center gap-2">
            <Activity className="w-3 h-3 text-green-400" />
            <span>Real-time Simulation</span>
          </div>
          <div className="flex items-center gap-2">
            <TrendingUp className="w-3 h-3 text-blue-400" />
            <span>60 FPS Rendering</span>
          </div>
          <div className="flex items-center gap-2">
            <Shield className="w-3 h-3 text-purple-400" />
            <span>WebGL Accelerated</span>
          </div>
        </div>
      </div>

      {/* Loading overlay for initial render */}
      <div className="absolute inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center pointer-events-none opacity-0 transition-opacity duration-500">
        <div className="text-white text-center">
          <div className="animate-spin w-8 h-8 border-2 border-white/20 border-t-white rounded-full mx-auto mb-2"></div>
          <div className="text-sm">Initializing 3D Building Simulation...</div>
        </div>
      </div>
    </div>
  );
}

