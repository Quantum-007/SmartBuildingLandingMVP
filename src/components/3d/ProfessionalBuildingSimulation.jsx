import React, { useRef, useState, useEffect } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Text, Box, Plane } from '@react-three/drei';
import * as THREE from 'three';

// Individual Floor Component
function Floor({ position, floorNumber, occupancy, temperature }) {
  const meshRef = useRef();
  const [hovered, setHovered] = useState(false);
  
  useFrame(() => {
    if (meshRef.current && hovered) {
      meshRef.current.rotation.y += 0.01;
    }
  });

  const floorColor = occupancy > 80 ? '#ef4444' : occupancy > 50 ? '#f59e0b' : '#10b981';
  
  return (
    <group position={position}>
      {/* Floor Structure */}
      <Box
        ref={meshRef}
        args={[8, 0.2, 6]}
        onPointerOver={() => setHovered(true)}
        onPointerOut={() => setHovered(false)}
      >
        <meshStandardMaterial 
          color={hovered ? '#3b82f6' : '#e5e7eb'} 
          transparent 
          opacity={0.8}
        />
      </Box>
      
      {/* Floor Walls */}
      <Box args={[8, 2.5, 0.1]} position={[0, 1.25, 3]}>
        <meshStandardMaterial color="#d1d5db" transparent opacity={0.3} />
      </Box>
      <Box args={[8, 2.5, 0.1]} position={[0, 1.25, -3]}>
        <meshStandardMaterial color="#d1d5db" transparent opacity={0.3} />
      </Box>
      <Box args={[0.1, 2.5, 6]} position={[4, 1.25, 0]}>
        <meshStandardMaterial color="#d1d5db" transparent opacity={0.3} />
      </Box>
      <Box args={[0.1, 2.5, 6]} position={[-4, 1.25, 0]}>
        <meshStandardMaterial color="#d1d5db" transparent opacity={0.3} />
      </Box>
      
      {/* Occupancy Indicator */}
      <Box args={[0.5, 0.5, 0.1]} position={[3.5, 1.5, 2.9]}>
        <meshStandardMaterial color={floorColor} />
      </Box>
      
      {/* Floor Number */}
      <Text
        position={[0, 1.5, 3.1]}
        fontSize={0.3}
        color="#374151"
        anchorX="center"
        anchorY="middle"
      >
        Floor {floorNumber}
      </Text>
      
      {/* Temperature Display */}
      <Text
        position={[3.5, 1, 2.9]}
        fontSize={0.2}
        color="#374151"
        anchorX="center"
        anchorY="middle"
      >
        {temperature}°F
      </Text>
    </group>
  );
}

// Robot Component
function Robot({ position, status, type }) {
  const meshRef = useRef();
  
  useFrame(() => {
    if (meshRef.current && status === 'active') {
      meshRef.current.position.x += Math.sin(Date.now() * 0.001) * 0.01;
    }
  });

  const robotColor = status === 'active' ? '#10b981' : status === 'charging' ? '#f59e0b' : '#ef4444';
  
  return (
    <group position={position} ref={meshRef}>
      {/* Robot Body */}
      <Box args={[0.3, 0.2, 0.3]}>
        <meshStandardMaterial color={robotColor} />
      </Box>
      
      {/* Robot Status Indicator */}
      <Box args={[0.1, 0.1, 0.1]} position={[0, 0.15, 0]}>
        <meshStandardMaterial 
          color={robotColor} 
          emissive={robotColor} 
          emissiveIntensity={0.3}
        />
      </Box>
      
      {/* Robot Type Label */}
      <Text
        position={[0, -0.3, 0]}
        fontSize={0.1}
        color="#374151"
        anchorX="center"
        anchorY="middle"
      >
        {type}
      </Text>
    </group>
  );
}

// Sensor Component
function Sensor({ position, type, value, status }) {
  const sensorColor = status === 'active' ? '#3b82f6' : '#ef4444';
  
  return (
    <group position={position}>
      {/* Sensor Body */}
      <Box args={[0.1, 0.1, 0.1]}>
        <meshStandardMaterial 
          color={sensorColor}
          emissive={sensorColor}
          emissiveIntensity={0.2}
        />
      </Box>
      
      {/* Sensor Reading */}
      <Text
        position={[0, -0.2, 0]}
        fontSize={0.08}
        color="#374151"
        anchorX="center"
        anchorY="middle"
      >
        {value}
      </Text>
    </group>
  );
}

// Main Building Component
function Building() {
  const buildingRef = useRef();
  const [selectedView, setSelectedView] = useState('overview');
  
  // Building data
  const floors = Array.from({ length: 25 }, (_, i) => ({
    number: i + 1,
    occupancy: Math.floor(Math.random() * 100),
    temperature: Math.floor(Math.random() * 10) + 68,
  }));

  const robots = [
    { id: 1, position: [2, 0.5, 1], status: 'active', type: 'Cleaning' },
    { id: 2, position: [-2, 0.5, -1], status: 'charging', type: 'Security' },
    { id: 3, position: [1, 0.5, -2], status: 'active', type: 'Delivery' },
    { id: 4, position: [-1, 0.5, 2], status: 'maintenance', type: 'Maintenance' },
  ];

  const sensors = [
    { id: 1, position: [3, 2, 2], type: 'temp', value: '72°F', status: 'active' },
    { id: 2, position: [-3, 2, -2], type: 'air', value: 'Good', status: 'active' },
    { id: 3, position: [0, 2, 3], type: 'occupancy', value: '85%', status: 'active' },
    { id: 4, position: [3, 2, -2], type: 'light', value: '450lx', status: 'active' },
  ];

  return (
    <group ref={buildingRef}>
      {/* Ground Plane */}
      <Plane args={[20, 20]} rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.1, 0]}>
        <meshStandardMaterial color="#f3f4f6" />
      </Plane>
      
      {/* Building Floors */}
      {floors.map((floor, index) => (
        <Floor
          key={floor.number}
          position={[0, index * 3, 0]}
          floorNumber={floor.number}
          occupancy={floor.occupancy}
          temperature={floor.temperature}
        />
      ))}
      
      {/* Robots (only on ground floor) */}
      {robots.map((robot) => (
        <Robot
          key={robot.id}
          position={robot.position}
          status={robot.status}
          type={robot.type}
        />
      ))}
      
      {/* Sensors (distributed across floors) */}
      {sensors.map((sensor, index) => (
        <Sensor
          key={sensor.id}
          position={[sensor.position[0], index * 6 + 2, sensor.position[2]]}
          type={sensor.type}
          value={sensor.value}
          status={sensor.status}
        />
      ))}
      
      {/* Building Title */}
      <Text
        position={[0, 80, 0]}
        fontSize={2}
        color="#374151"
        anchorX="center"
        anchorY="middle"
      >
        QuantumEstate Tower
      </Text>
    </group>
  );
}

// Main Component
export default function ProfessionalBuildingSimulation() {
  const [viewMode, setViewMode] = useState('overview');
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const timer = setTimeout(() => setIsLoading(false), 1000);
    return () => clearTimeout(timer);
  }, []);

  if (isLoading) {
    return (
      <div className="w-full h-96 bg-gray-50 rounded-xl flex items-center justify-center">
        <div className="text-center">
          <div className="w-8 h-8 border-2 border-gray-300 border-t-gray-600 rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-600">Loading 3D Building Simulation...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="w-full h-96 bg-white rounded-xl border border-gray-200 overflow-hidden">
      {/* Controls */}
      <div className="p-4 border-b border-gray-100 bg-gray-50">
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-semibold text-gray-900">Live Building Simulation</h3>
          <div className="flex space-x-2">
            <button
              onClick={() => setViewMode('overview')}
              className={`px-3 py-1 text-sm rounded-md transition-colors ${
                viewMode === 'overview'
                  ? 'bg-gray-900 text-white'
                  : 'bg-white text-gray-600 hover:bg-gray-100'
              }`}
            >
              Overview
            </button>
            <button
              onClick={() => setViewMode('thermal')}
              className={`px-3 py-1 text-sm rounded-md transition-colors ${
                viewMode === 'thermal'
                  ? 'bg-gray-900 text-white'
                  : 'bg-white text-gray-600 hover:bg-gray-100'
              }`}
            >
              Thermal
            </button>
            <button
              onClick={() => setViewMode('occupancy')}
              className={`px-3 py-1 text-sm rounded-md transition-colors ${
                viewMode === 'occupancy'
                  ? 'bg-gray-900 text-white'
                  : 'bg-white text-gray-600 hover:bg-gray-100'
              }`}
            >
              Occupancy
            </button>
          </div>
        </div>
      </div>

      {/* 3D Canvas */}
      <div className="h-80">
        <Canvas
          camera={{ position: [15, 40, 15], fov: 60 }}
          style={{ background: '#f9fafb' }}
        >
          <ambientLight intensity={0.6} />
          <directionalLight position={[10, 10, 5]} intensity={1} />
          <pointLight position={[-10, -10, -5]} intensity={0.3} />
          
          <Building />
          
          <OrbitControls
            enablePan={true}
            enableZoom={true}
            enableRotate={true}
            minDistance={10}
            maxDistance={100}
            minPolarAngle={0}
            maxPolarAngle={Math.PI / 2}
          />
        </Canvas>
      </div>

      {/* Stats */}
      <div className="p-4 bg-gray-50 border-t border-gray-100">
        <div className="grid grid-cols-4 gap-4 text-center">
          <div>
            <div className="text-lg font-semibold text-gray-900">25</div>
            <div className="text-xs text-gray-600">Floors</div>
          </div>
          <div>
            <div className="text-lg font-semibold text-gray-900">4</div>
            <div className="text-xs text-gray-600">Robots</div>
          </div>
          <div>
            <div className="text-lg font-semibold text-gray-900">127</div>
            <div className="text-xs text-gray-600">Sensors</div>
          </div>
          <div>
            <div className="text-lg font-semibold text-gray-900">450K</div>
            <div className="text-xs text-gray-600">Sq Ft</div>
          </div>
        </div>
      </div>
    </div>
  );
}

