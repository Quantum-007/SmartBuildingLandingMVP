import { Routes, Route } from 'react-router-dom'
import SimpleWorkingOwnerDashboard from '../components/premium/SimpleWorkingOwnerDashboard'
import EnergyManagement from './EnergyManagement'
import MarylandNeighborhoodPower from '../components/MarylandNeighborhoodPower'
import FunctionalBuildingSimulation from '../components/3d/FunctionalBuildingSimulation'
import OwnerNav from '../components/OwnerNav'

export default function OwnerDashboard() {
  return (
    <div className="min-h-screen bg-gray-50">
      <OwnerNav />
      <Routes>
        <Route index element={<SimpleWorkingOwnerDashboard />} />
        <Route path="energy" element={<div className="p-6"><EnergyManagement /></div>} />
        <Route path="microgrid" element={<div className="p-6"><MarylandNeighborhoodPower embedded /></div>} />
        <Route path="neighborhood" element={<div className="p-6"><MarylandNeighborhoodPower embedded /></div>} />
        <Route
          path="simulation"
          element={(
            <div className="p-6 space-y-4">
              <div>
                <h2 className="text-2xl font-bold text-gray-900">Building Simulation</h2>
                <p className="text-gray-600">Live floor-level view of the Bethesda campus, including the energy overlay that feeds the neighborhood microgrid.</p>
              </div>
              <FunctionalBuildingSimulation />
            </div>
          )}
        />
      </Routes>
    </div>
  )
}
