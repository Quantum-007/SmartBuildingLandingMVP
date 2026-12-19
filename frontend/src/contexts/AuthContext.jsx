import { createContext, useContext, useState, useEffect } from 'react'

const AuthContext = createContext()

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [token, setToken] = useState(localStorage.getItem('token'))

  // API base URL - override with VITE_API_BASE_URL when needed
  const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000/api/v1'

  useEffect(() => {
    // Check if user is already logged in
    const savedUser = localStorage.getItem('user')
    const savedToken = localStorage.getItem('token')
    
    if (savedToken && savedUser) {
      try {
        const userData = JSON.parse(savedUser)
        setUser(userData)
        setToken(savedToken)
      } catch (error) {
        console.error('Error parsing saved user data:', error)
        logout()
      }
    }
    setLoading(false)
  }, [])

  const login = async (email, password) => {
    setLoading(true)
    try {
      const response = await fetch(`${API_BASE_URL}/auth/login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ email, password }),
      })

      if (response.ok) {
        const data = await response.json()
        const accessToken = data.access_token || data.token
        setToken(accessToken)
        setUser(data.user)
        localStorage.setItem('token', accessToken)
        localStorage.setItem('user', JSON.stringify(data.user))
        return { success: true }
      } else {
        const errorData = await response.json()
        return { success: false, error: errorData.error || 'Login failed' }
      }
    } catch (error) {
      console.error('Login error:', error)
      return { success: false, error: 'Network error. Please try again.' }
    } finally {
      setLoading(false)
    }
  }

  const demoLogin = async (role) => {
    setLoading(true)
    try {
      // Create demo user data based on role
      const demoUsers = {
        owner: {
          id: 1,
          name: 'John Smith',
          email: 'owner@quantumestate.com',
          role: 'owner',
          avatar: null,
          buildings: ['Quantum Tower', 'Smart Plaza'],
          permissions: ['all']
        },
        super: {
          id: 2,
          name: 'Sarah Johnson',
          email: 'super@quantumestate.com',
          role: 'super',
          avatar: null,
          building: 'Quantum Tower',
          permissions: ['maintenance', 'security', 'robots']
        },
        employee: {
          id: 3,
          name: 'Mike Chen',
          email: 'employee@quantumestate.com',
          role: 'employee',
          avatar: null,
          building: 'Quantum Tower',
          department: 'Engineering',
          permissions: ['health', 'services']
        }
      }

      const demoUser = demoUsers[role]
      if (demoUser) {
        // Create a demo token
        const demoToken = `demo_${role}_${Date.now()}`
        
        setToken(demoToken)
        setUser(demoUser)
        localStorage.setItem('token', demoToken)
        localStorage.setItem('user', JSON.stringify(demoUser))
        
        return { success: true }
      } else {
        return { success: false, error: 'Invalid demo role' }
      }
    } catch (error) {
      console.error('Demo login error:', error)
      return { success: false, error: 'Demo login failed. Please try again.' }
    } finally {
      setLoading(false)
    }
  }

  const logout = () => {
    setUser(null)
    setToken(null)
    localStorage.removeItem('token')
    localStorage.removeItem('user')
  }

  const register = async (userData) => {
    try {
      const response = await fetch(`${API_BASE_URL}/auth/register`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(userData)
      })

      const data = await response.json()

      if (response.ok) {
        return { success: true, message: data.message }
      } else {
        return { success: false, error: data.error || 'Registration failed' }
      }
    } catch (error) {
      console.error('Registration error:', error)
      return { success: false, error: 'Network error. Please try again.' }
    }
  }

  // API helper function with authentication
  const apiCall = async (endpoint, options = {}) => {
    const url = `${API_BASE_URL}${endpoint}`
    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...(token && { 'Authorization': `Bearer ${token}` }),
        ...options.headers
      },
      ...options
    }

    try {
      const response = await fetch(url, config)
      
      if (response.status === 401) {
        // Token expired or invalid
        logout()
        throw new Error('Authentication required')
      }

      const data = await response.json()
      
      if (!response.ok) {
        throw new Error(data.error || 'API request failed')
      }

      return data
    } catch (error) {
      console.error('API call failed:', error)
      throw error
    }
  }

  const value = {
    user,
    token,
    loading,
    login,
    demoLogin,
    logout,
    register,
    apiCall,
    isAuthenticated: !!user,
    isOwner: user?.role === 'owner',
    isSuper: user?.role === 'super',
    isEmployee: user?.role === 'employee'
  }

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  )
}

