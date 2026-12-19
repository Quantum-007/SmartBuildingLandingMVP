import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider } from './contexts/AuthContext'
import { ThemeProvider } from './contexts/ThemeContext'
import DemoSelector from './pages/DemoSelector'
import LoginPage from './pages/LoginPage'
import OwnerDashboard from './pages/OwnerDashboard'
import SuperDashboard from './pages/SuperDashboard'
import EmployeeDashboard from './pages/EmployeeDashboard'
import './App.css'

function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <Router>
          <div className="min-h-screen bg-background">
            <Routes>
              {/* Main Demo Selector */}
              <Route path="/" element={<DemoSelector />} />
              
              {/* Login Page (optional) */}
              <Route path="/login" element={<LoginPage />} />
              
              {/* Direct Dashboard Access */}
              <Route path="/owner/*" element={<OwnerDashboard />} />
              <Route path="/super/*" element={<SuperDashboard />} />
              <Route path="/employee/*" element={<EmployeeDashboard />} />
              
              {/* Catch all route */}
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </div>
        </Router>
      </AuthProvider>
    </ThemeProvider>
  )
}

export default App

