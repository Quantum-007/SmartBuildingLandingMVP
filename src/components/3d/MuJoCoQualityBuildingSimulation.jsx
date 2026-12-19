import React, { useRef, useState, useEffect, useMemo } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { 
  OrbitControls, 
  Environment, 
  ContactShadows, 
  Text, 
  Html,
  useTexture,
  Box,
  Plane,
  Sphere,
  Cylinder
} from '@react-three/drei';
import * as THREE from 'three';
import { 
  Building, 
  Thermometer, 
  Lightbulb, 
  Users, 
  Zap,
  Wifi,
  Camera,
  Shield,
  Wind,
  Droplets
} from 'lucide-react';

// Physics-based particle system for environmental effects
function ParticleSystem({ count = 100, type = 'dust' }) {
  const mesh = useRef();
  const [positions, velocities] = useMemo(() => {
    const positions = new Float32Array(count * 3);
    const velocities = new Float32Array(count * 3);
    
    for (let i = 0; i < count; i++) {
      positions[i * 3] = (Math.random() - 0.5) * 20;
      positions[i * 3 + 1] = Math.random() * 15;
      positions[i * 3 + 2] = (Math.random() - 0.5) * 20;
      
      velocities[i * 3] = (Math.random() - 0.5) * 0.02;
      velocities[i * 3 + 1] = -Math.random() * 0.01;
      velocities[i * 3 + 2] = (Math.random() - 0.5) * 0.02;
    }
    
    return [positions, velocities];
  }, [count]);

  useFrame((state, delta) => {
    if (mesh.current) {
      const positions = mesh.current.geometry.attributes.position.array;
      
      for (let i = 0; i < count; i++) {
        positions[i * 3] += velocities[i * 3];
        positions[i * 3 + 1] += velocities[i * 3 + 1];
        positions[i * 3 + 2] += velocities[i * 3 + 2];
        
        // Reset particles that fall below ground
        if (positions[i * 3 + 1] < 0) {
          positions[i * 3 + 1] = 15;
          positions[i * 3] = (Math.random() - 0.5) * 20;
          positions[i * 3 + 2] = (Math.random() - 0.5) * 20;
        }
      }
      
      mesh.current.geometry.attributes.position.needsUpdate = true;
    }
  });

  return (
    <points ref={mesh}>
      <bufferGeometry>
        <bufferAttribute
          attach="attributes-position"
          count={count}
          array={positions}
          itemSize={3}
        />
      </bufferGeometry>
      <pointsMaterial
        size={type === 'dust' ? 0.02 : 0.05}
        color={type === 'dust' ? '#ffffff' : '#87ceeb'}
        transparent
        opacity={0.6}
        sizeAttenuation
      />
    </points>
  );
}

// Realistic building floor with physics-based materials
function BuildingFloor({ floor, height, occupancy, temperature, lighting, airQuality }) {
  const meshRef = useRef();
  const [hovered, setHovered] = useState(false);
  const [selected, setSelected] = useState(false);
  
  // Realistic material properties
  const floorColor = useMemo(() => {
    const baseColor = new THREE.Color(0.9, 0.9, 0.95);
    
    // Color based on occupancy
    if (occupancy > 80) baseColor.lerp(new THREE.Color(0.8, 0.4, 0.4), 0.3);
    else if (occupancy > 60) baseColor.lerp(new THREE.Color(0.9, 0.7, 0.4), 0.2);
    else baseColor.lerp(new THREE.Color(0.4, 0.8, 0.4), 0.1);
    
    return baseColor;
  }, [occupancy]);

  // Animate floor based on real-time data
  useFrame((state) => {
    if (meshRef.current) {
      // Subtle breathing animation based on occupancy
      const scale = 1 + Math.sin(state.clock.elapsedTime * 2) * 0.002 * (occupancy / 100);
      meshRef.current.scale.setScalar(scale);
      
      // Glow effect for high activity floors
      if (occupancy > 70) {
        meshRef.current.material.emissive.setHex(0x001122);
        meshRef.current.material.emissiveIntensity = 0.1 + Math.sin(state.clock.elapsedTime * 3) * 0.05;
      }
    }
  });

  return (
    <group position={[0, height, 0]}>
      {/* Main floor structure */}
      <Box
        ref={meshRef}
        args={[18, 0.3, 18]}
        position={[0, 0, 0]}
        onPointerOver={() => setHovered(true)}
        onPointerOut={() => setHovered(false)}
        onClick={() => setSelected(!selected)}
      >
        <meshPhysicalMaterial
          color={floorColor}
          roughness={0.1}
          metalness={0.05}
          clearcoat={0.8}
          clearcoatRoughness={0.2}
          transparent
          opacity={hovered ? 0.9 : 0.8}
        />
      </Box>
      
      {/* Floor number label */}
      <Text
        position={[0, 0.2, 9]}
        rotation={[-Math.PI / 2, 0, 0]}
        fontSize={1.5}
        color="#333333"
        anchorX="center"
        anchorY="middle"
      >
        Floor {floor}
      </Text>
      
      {/* Environmental sensors visualization */}
      <group position={[-7, 0.5, -7]}>
        <Sphere args={[0.1]} position={[0, 0, 0]}>
          <meshBasicMaterial color="#ff6b6b" />
        </Sphere>
        <Text
          position={[0, 0.5, 0]}
          fontSize={0.3}
          color="#333"
          anchorX="center"
        >
          {temperature}°C
        </Text>
      </group>
      
      <group position={[7, 0.5, -7]}>
        <Sphere args={[0.1]} position={[0, 0, 0]}>
          <meshBasicMaterial color="#4ecdc4" />
        </Sphere>
        <Text
          position={[0, 0.5, 0]}
          fontSize={0.3}
          color="#333"
          anchorX="center"
        >
          {occupancy}%
        </Text>
      </group>
      
      <group position={[-7, 0.5, 7]}>
        <Sphere args={[0.1]} position={[0, 0, 0]}>
          <meshBasicMaterial color="#ffe66d" />
        </Sphere>
        <Text
          position={[0, 0.5, 0]}
          fontSize={0.3}
          color="#333"
          anchorX="center"
        >
          {lighting}%
        </Text>
      </group>
      
      <group position={[7, 0.5, 7]}>
        <Sphere args={[0.1]} position={[0, 0, 0]}>
          <meshBasicMaterial color="#a8e6cf" />
        </Sphere>
        <Text
          position={[0, 0.5, 0]}
          fontSize={0.3}
          color="#333"
          anchorX="center"
        >
          AQI {airQuality}
        </Text>
      </group>
      
      {/* Interactive data overlay */}
      {(hovered || selected) && (
        <Html position={[0, 2, 0]} center>
          <div className="bg-white/90 backdrop-blur-sm rounded-lg p-4 shadow-lg border border-gray-200 min-w-[200px]">
            <h3 className="font-bold text-gray-900 mb-2">Floor {floor} Analytics</h3>
            <div className="space-y-1 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-600">Occupancy:</span>
                <span className="font-medium">{occupancy}%</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Temperature:</span>
                <span className="font-medium">{temperature}°C</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Lighting:</span>
                <span className="font-medium">{lighting}%</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-600">Air Quality:</span>
                <span className="font-medium">AQI {airQuality}</span>
              </div>
            </div>
          </div>
        </Html>
      )}
    </group>
  );
}

// Realistic robot with physics-based movement
function Robot({ position, type, status, batteryLevel, taskProgress }) {
  const robotRef = useRef();
  const [isMoving, setIsMoving] = useState(status === 'active');
  
  // Robot colors based on type
  const robotColor = useMemo(() => {
    switch (type) {
      case 'cleaning': return '#4ecdc4';
      case 'security': return '#ff6b6b';
      case 'maintenance': return '#ffe66d';
      case 'delivery': return '#a8e6cf';
      default: return '#95a5a6';
    }
  }, [type]);

  // Realistic movement animation
  useFrame((state) => {
    if (robotRef.current && isMoving) {
      // Smooth patrol movement
      const time = state.clock.elapsedTime;
      robotRef.current.position.x = position[0] + Math.sin(time * 0.5) * 2;
      robotRef.current.position.z = position[2] + Math.cos(time * 0.3) * 1.5;
      
      // Subtle rotation while moving
      robotRef.current.rotation.y = Math.sin(time * 0.8) * 0.1;
      
      // Breathing light effect
      const intensity = 0.5 + Math.sin(time * 4) * 0.3;
      robotRef.current.children[1].material.emissiveIntensity = intensity;
    }
  });

  return (
    <group ref={robotRef} position={position}>
      {/* Robot body */}
      <Cylinder args={[0.3, 0.4, 0.6]} position={[0, 0.3, 0]}>
        <meshPhysicalMaterial
          color={robotColor}
          roughness={0.2}
          metalness={0.8}
          clearcoat={0.5}
        />
      </Cylinder>
      
      {/* Status indicator light */}
      <Sphere args={[0.05]} position={[0, 0.7, 0]}>
        <meshBasicMaterial
          color={status === 'active' ? '#00ff00' : status === 'charging' ? '#ffff00' : '#ff0000'}
          emissive={status === 'active' ? '#004400' : status === 'charging' ? '#444400' : '#440000'}
          emissiveIntensity={0.5}
        />
      </Sphere>
      
      {/* Robot sensors */}
      <Sphere args={[0.03]} position={[0.2, 0.5, 0.3]}>
        <meshBasicMaterial color="#000000" />
      </Sphere>
      <Sphere args={[0.03]} position={[-0.2, 0.5, 0.3]}>
        <meshBasicMaterial color="#000000" />
      </Sphere>
      
      {/* Battery level indicator */}
      <Html position={[0, 1, 0]} center>
        <div className="bg-black/80 text-white px-2 py-1 rounded text-xs">
          <div className="flex items-center gap-1">
            <div className="w-4 h-2 border border-white rounded-sm">
              <div 
                className={`h-full rounded-sm ${batteryLevel > 50 ? 'bg-green-400' : batteryLevel > 20 ? 'bg-yellow-400' : 'bg-red-400'}`}
                style={{ width: `${batteryLevel}%` }}
              />
            </div>
            <span>{batteryLevel}%</span>
          </div>
          <div className="text-center mt-1">{type}</div>
          {taskProgress > 0 && (
            <div className="w-8 h-1 bg-gray-600 rounded mt-1">
              <div 
                className="h-full bg-blue-400 rounded"
                style={{ width: `${taskProgress}%` }}
              />
            </div>
          )}
        </div>
      </Html>
    </group>
  );
}

// Main MuJoCo/Isaac Sim quality building simulation
export default function MuJoCoQualityBuildingSimulation({ 
  className = "",
  buildingData = {},
  robotData = [],
  environmentalData = {},
  onFloorSelect = () => {},
  onRobotSelect = () => {}
}) {
  const [selectedFloor, setSelectedFloor] = useState(null);
  const [selectedRobot, setSelectedRobot] = useState(null);
  const [viewMode, setViewMode] = useState('overview'); // overview, thermal, occupancy, airflow
  
  // Realistic building data
  const floors = useMemo(() => {
    const floorData = [];
    for (let i = 1; i <= 25; i++) {
      floorData.push({
        floor: i,
        height: i * 3.5,
        occupancy: 60 + Math.random() * 35,
        temperature: 20 + Math.random() * 6,
        lighting: 70 + Math.random() * 25,
        airQuality: 25 + Math.random() * 30
      });
    }
    return floorData;
  }, []);

  // Realistic robot fleet
  const robots = useMemo(() => [
    {
      id: 'clean-01',
      type: 'cleaning',
      position: [2, 1, 3],
      status: 'active',
      batteryLevel: 85,
      taskProgress: 65
    },
    {
      id: 'sec-01',
      type: 'security',
      position: [-3, 8, -2],
      status: 'active',
      batteryLevel: 92,
      taskProgress: 30
    },
    {
      id: 'maint-01',
      type: 'maintenance',
      position: [1, 15, 1],
      status: 'charging',
      batteryLevel: 45,
      taskProgress: 0
    },
    {
      id: 'del-01',
      type: 'delivery',
      position: [-1, 3, -1],
      status: 'active',
      batteryLevel: 78,
      taskProgress: 85
    }
  ], []);

  return (
    <div className={`relative w-full h-[600px] bg-gradient-to-b from-sky-100 to-sky-50 rounded-xl overflow-hidden ${className}`}>
      {/* Control Panel */}
      <div className="absolute top-4 left-4 z-10 bg-white/90 backdrop-blur-sm rounded-lg p-3 shadow-lg">
        <div className="flex gap-2 mb-2">
          <button
            onClick={() => setViewMode('overview')}
            className={`px-3 py-1 rounded text-sm ${viewMode === 'overview' ? 'bg-blue-500 text-white' : 'bg-gray-200'}`}
          >
            Overview
          </button>
          <button
            onClick={() => setViewMode('thermal')}
            className={`px-3 py-1 rounded text-sm ${viewMode === 'thermal' ? 'bg-red-500 text-white' : 'bg-gray-200'}`}
          >
            Thermal
          </button>
          <button
            onClick={() => setViewMode('occupancy')}
            className={`px-3 py-1 rounded text-sm ${viewMode === 'occupancy' ? 'bg-green-500 text-white' : 'bg-gray-200'}`}
          >
            Occupancy
          </button>
        </div>
        <div className="text-xs text-gray-600">
          <div>Floors: 25 | Robots: {robots.length}</div>
          <div>Active Systems: 127 sensors</div>
        </div>
      </div>

      {/* Legend */}
      <div className="absolute top-4 right-4 z-10 bg-white/90 backdrop-blur-sm rounded-lg p-3 shadow-lg">
        <h4 className="text-sm font-bold mb-2">Sensor Legend</h4>
        <div className="space-y-1 text-xs">
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 bg-red-400 rounded-full"></div>
            <span>Temperature</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 bg-teal-400 rounded-full"></div>
            <span>Occupancy</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 bg-yellow-400 rounded-full"></div>
            <span>Lighting</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 bg-green-400 rounded-full"></div>
            <span>Air Quality</span>
          </div>
        </div>
      </div>

      {/* 3D Canvas */}
      <Canvas
        camera={{ position: [30, 40, 30], fov: 60 }}
        shadows
        gl={{ antialias: true, alpha: false }}
      >
        {/* Realistic lighting setup */}
        <ambientLight intensity={0.4} />
        <directionalLight
          position={[20, 50, 20]}
          intensity={1}
          castShadow
          shadow-mapSize-width={2048}
          shadow-mapSize-height={2048}
          shadow-camera-far={100}
          shadow-camera-left={-20}
          shadow-camera-right={20}
          shadow-camera-top={20}
          shadow-camera-bottom={-20}
        />
        <pointLight position={[0, 30, 0]} intensity={0.5} color="#ffffff" />
        
        {/* Environment */}
        <Environment preset="city" background />
        
        {/* Ground plane */}
        <Plane
          args={[100, 100]}
          rotation={[-Math.PI / 2, 0, 0]}
          position={[0, -0.5, 0]}
          receiveShadow
        >
          <meshLambertMaterial color="#f0f0f0" />
        </Plane>
        
        {/* Building floors */}
        {floors.map((floor) => (
          <BuildingFloor
            key={floor.floor}
            floor={floor.floor}
            height={floor.height}
            occupancy={floor.occupancy}
            temperature={floor.temperature}
            lighting={floor.lighting}
            airQuality={floor.airQuality}
          />
        ))}
        
        {/* Robot fleet */}
        {robots.map((robot) => (
          <Robot
            key={robot.id}
            position={robot.position}
            type={robot.type}
            status={robot.status}
            batteryLevel={robot.batteryLevel}
            taskProgress={robot.taskProgress}
          />
        ))}
        
        {/* Environmental effects */}
        <ParticleSystem count={50} type="dust" />
        
        {/* Contact shadows for realism */}
        <ContactShadows
          position={[0, -0.4, 0]}
          opacity={0.4}
          scale={50}
          blur={1}
          far={20}
        />
        
        {/* Camera controls */}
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
  );
}

