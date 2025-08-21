import React, { useState, useRef, useEffect } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Text } from '@react-three/drei';
import * as THREE from 'three';

const FunctionalBuildingSimulation = () => {
  const [viewMode, setViewMode] = useState('overview');
  const [selectedFloor, setSelectedFloor] = useState(null);
  const [sensorData, setSensorData] = useState({});

  // Generate realistic sensor data
  useEffect(() => {
    const generateSensorData = () => {
      const data = {};
      for (let floor = 1; floor <= 25; floor++) {
        data[floor] = {
          temperature: 68 + Math.random() * 8, // 68-76°F
          occupancy: Math.floor(Math.random() * 100), // 0-100%
          airQuality: 85 + Math.random() * 15, // 85-100%
          lighting: Math.random() > 0.3 ? 'auto' : 'manual',
          hvacStatus: Math.random() > 0.2 ? 'active' : 'idle'
        };
      }
      setSensorData(data);
    };

    generateSensorData();
    const interval = setInterval(generateSensorData, 5000);
    return () => clearInterval(interval);
  }, []);

  const Building = () => {
    const buildingRef = useRef();
    const [hoveredFloor, setHoveredFloor] = useState(null);

    useFrame((state) => {
      if (buildingRef.current) {
        buildingRef.current.rotation.y = Math.sin(state.clock.elapsedTime * 0.1) * 0.1;
      }
    });

    const getFloorColor = (floor) => {
      const data = sensorData[floor];
      if (!data) return '#4A90E2';

      switch (viewMode) {
        case 'thermal':
          const temp = data.temperature;
          if (temp < 70) return '#3B82F6'; // Blue - Cool
          if (temp < 73) return '#10B981'; // Green - Optimal
          if (temp < 76) return '#F59E0B'; // Yellow - Warm
          return '#EF4444'; // Red - Hot
        
        case 'occupancy':
          const occupancy = data.occupancy;
          if (occupancy < 25) return '#6B7280'; // Gray - Low
          if (occupancy < 50) return '#3B82F6'; // Blue - Medium
          if (occupancy < 75) return '#F59E0B'; // Yellow - High
          return '#EF4444'; // Red - Very High
        
        default:
          return hoveredFloor === floor ? '#10B981' : '#4A90E2';
      }
    };

    const floors = [];
    for (let i = 1; i <= 25; i++) {
      floors.push(
        <group key={i} position={[0, i * 0.4 - 5, 0]}>
          <mesh
            onPointerEnter={() => setHoveredFloor(i)}
            onPointerLeave={() => setHoveredFloor(null)}
            onClick={() => setSelectedFloor(i)}
          >
            <boxGeometry args={[4, 0.3, 3]} />
            <meshStandardMaterial 
              color={getFloorColor(i)}
              transparent
              opacity={hoveredFloor === i || selectedFloor === i ? 0.9 : 0.7}
            />
          </mesh>
          
          {/* Floor number */}
          <Text
            position={[2.2, 0, 0]}
            fontSize={0.15}
            color="white"
            anchorX="center"
            anchorY="middle"
          >
            {i}
          </Text>

          {/* Sensor indicators */}
          {viewMode !== 'overview' && sensorData[i] && (
            <>
              {/* Temperature sensor */}
              <mesh position={[-1.8, 0.2, 1.2]}>
                <sphereGeometry args={[0.05]} />
                <meshStandardMaterial color={viewMode === 'thermal' ? '#FF6B6B' : '#4ECDC4'} />
              </mesh>
              
              {/* Occupancy sensor */}
              <mesh position={[1.8, 0.2, 1.2]}>
                <sphereGeometry args={[0.05]} />
                <meshStandardMaterial color={viewMode === 'occupancy' ? '#45B7D1' : '#96CEB4'} />
              </mesh>
              
              {/* HVAC unit */}
              <mesh position={[0, 0.2, -1.3]}>
                <boxGeometry args={[0.3, 0.1, 0.2]} />
                <meshStandardMaterial 
                  color={sensorData[i].hvacStatus === 'active' ? '#4ECDC4' : '#95A5A6'} 
                />
              </mesh>
            </>
          )}
        </group>
      );
    }

    return (
      <group ref={buildingRef}>
        {floors}
        
        {/* Building base */}
        <mesh position={[0, -5.5, 0]}>
          <boxGeometry args={[4.5, 0.5, 3.5]} />
          <meshStandardMaterial color="#2C3E50" />
        </mesh>
        
        {/* Building top */}
        <mesh position={[0, 5.5, 0]}>
          <coneGeometry args={[2.5, 1, 8]} />
          <meshStandardMaterial color="#34495E" />
        </mesh>
      </group>
    );
  };

  const Robots = () => {
    const robots = [
      { id: 1, position: [-3, -4, 2], status: 'cleaning', color: '#4ECDC4' },
      { id: 2, position: [3, 2, -2], status: 'security', color: '#FF6B6B' },
      { id: 3, position: [-2, 4, 1], status: 'maintenance', color: '#F7DC6F' },
      { id: 4, position: [2, -2, -1], status: 'delivery', color: '#BB8FCE' }
    ];

    return (
      <>
        {robots.map((robot) => (
          <group key={robot.id} position={robot.position}>
            <mesh>
              <cylinderGeometry args={[0.1, 0.1, 0.2]} />
              <meshStandardMaterial color={robot.color} />
            </mesh>
            <Text
              position={[0, 0.3, 0]}
              fontSize={0.08}
              color="white"
              anchorX="center"
              anchorY="middle"
            >
              {robot.status.toUpperCase()}
            </Text>
          </group>
        ))}
      </>
    );
  };

  const getViewModeDescription = () => {
    switch (viewMode) {
      case 'thermal':
        return 'Blue: Cool (68-70°F) | Green: Optimal (70-73°F) | Yellow: Warm (73-76°F) | Red: Hot (76°F+)';
      case 'occupancy':
        return 'Gray: Low (0-25%) | Blue: Medium (25-50%) | Yellow: High (50-75%) | Red: Very High (75%+)';
      default:
        return 'Interactive 3D building visualization with real-time sensor data';
    }
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900">Live Building Simulation</h3>
        <div className="flex space-x-2">
          {['overview', 'thermal', 'occupancy'].map((mode) => (
            <button
              key={mode}
              onClick={() => setViewMode(mode)}
              className={`px-3 py-1 rounded-lg text-sm font-medium transition-colors ${
                viewMode === mode
                  ? 'bg-gray-900 text-white'
                  : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
              }`}
            >
              {mode.charAt(0).toUpperCase() + mode.slice(1)}
            </button>
          ))}
        </div>
      </div>

      <p className="text-sm text-gray-600 mb-4">{getViewModeDescription()}</p>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* 3D Visualization */}
        <div className="lg:col-span-2">
          <div className="bg-gray-900 rounded-lg overflow-hidden" style={{ height: '500px' }}>
            <Canvas camera={{ position: [8, 5, 8], fov: 60 }}>
              <ambientLight intensity={0.4} />
              <pointLight position={[10, 10, 10]} intensity={1} />
              <pointLight position={[-10, -10, -10]} intensity={0.5} />
              <Building />
              <Robots />
              <OrbitControls enablePan={true} enableZoom={true} enableRotate={true} />
            </Canvas>
          </div>
        </div>

        {/* Floor Details */}
        <div className="space-y-4">
          <div className="bg-gray-50 rounded-lg p-4">
            <h4 className="font-medium text-gray-900 mb-3">Building Stats</h4>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-600">Total Floors:</span>
                <span className="font-medium">25</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Active Sensors:</span>
                <span className="font-medium">127</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Robots Deployed:</span>
                <span className="font-medium">4</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Avg Temperature:</span>
                <span className="font-medium">
                  {Object.values(sensorData).length > 0 
                    ? Math.round(Object.values(sensorData).reduce((sum, data) => sum + data.temperature, 0) / Object.values(sensorData).length)
                    : 72}°F
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Avg Occupancy:</span>
                <span className="font-medium">
                  {Object.values(sensorData).length > 0 
                    ? Math.round(Object.values(sensorData).reduce((sum, data) => sum + data.occupancy, 0) / Object.values(sensorData).length)
                    : 65}%
                </span>
              </div>
            </div>
          </div>

          {selectedFloor && sensorData[selectedFloor] && (
            <div className="bg-blue-50 rounded-lg p-4 border border-blue-200">
              <h4 className="font-medium text-gray-900 mb-3">Floor {selectedFloor} Details</h4>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-600">Temperature:</span>
                  <span className="font-medium">{Math.round(sensorData[selectedFloor].temperature)}°F</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Occupancy:</span>
                  <span className="font-medium">{sensorData[selectedFloor].occupancy}%</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Air Quality:</span>
                  <span className="font-medium">{Math.round(sensorData[selectedFloor].airQuality)}%</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">HVAC Status:</span>
                  <span className={`font-medium ${sensorData[selectedFloor].hvacStatus === 'active' ? 'text-green-600' : 'text-gray-600'}`}>
                    {sensorData[selectedFloor].hvacStatus}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Lighting:</span>
                  <span className="font-medium">{sensorData[selectedFloor].lighting}</span>
                </div>
              </div>
            </div>
          )}

          <div className="bg-gray-50 rounded-lg p-4">
            <h4 className="font-medium text-gray-900 mb-3">Legend</h4>
            <div className="space-y-2 text-xs">
              <div className="flex items-center space-x-2">
                <div className="w-3 h-3 bg-red-500 rounded"></div>
                <span>Temperature Sensor</span>
              </div>
              <div className="flex items-center space-x-2">
                <div className="w-3 h-3 bg-blue-500 rounded"></div>
                <span>Occupancy Sensor</span>
              </div>
              <div className="flex items-center space-x-2">
                <div className="w-3 h-3 bg-green-500 rounded"></div>
                <span>HVAC Unit (Active)</span>
              </div>
              <div className="flex items-center space-x-2">
                <div className="w-3 h-3 bg-gray-500 rounded"></div>
                <span>HVAC Unit (Idle)</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default FunctionalBuildingSimulation;

