import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider } from './contexts/AuthContext'
import { ThemeProvider } from './contexts/ThemeContext'
import DemoSelector from './pages/DemoSelector'
import LoginPage from './pages/LoginPage'
import OwnerDashboard from './pages/OwnerDashboard'
import SuperDashboard from './pages/SuperDashboard'
import EmployeeDashboard from './pages/EmployeeDashboard'
import LandingPage from './pages/LandingPage'
import FeaturesPage from './pages/FeaturesPage'
import ContactPage from './pages/ContactPage'
import ProductPage from './pages/ProductPage'
import DocsPage from './pages/DocsPage'
import EnergyManagement from './pages/EnergyManagement'
import MarylandNeighborhoodPower from './components/MarylandNeighborhoodPower'
import './App.css'

function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <Router>
          <div className="min-h-screen bg-background">
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/product" element={<ProductPage />} />
              <Route path="/docs" element={<DocsPage />} />
              <Route path="/demo" element={<DemoSelector />} />
              <Route path="/features" element={<FeaturesPage />} />
              <Route path="/contact" element={<ContactPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/microgrid" element={<MarylandNeighborhoodPower />} />
              <Route path="/neighborhood" element={<MarylandNeighborhoodPower />} />
              <Route path="/energy" element={<div className="p-6 bg-gray-50 min-h-screen"><EnergyManagement /></div>} />

              <Route path="/owner/*" element={<OwnerDashboard />} />
              <Route path="/super/*" element={<SuperDashboard />} />
              <Route path="/employee/*" element={<EmployeeDashboard />} />

              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </div>
        </Router>
      </AuthProvider>
    </ThemeProvider>
  )
}

export default App
