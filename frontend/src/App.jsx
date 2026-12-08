import { useEffect, useState } from 'react'
import Dashboard from './pages/Dashboard'
import Login from './pages/Login'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8001'

function App() {
  const [token, setToken] = useState(
    () => sessionStorage.getItem('facelog_access_token')
  )
  const [checking, setChecking] = useState(true)

  useEffect(() => {
    let cancelled = false

    const verifySession = async () => {
      if (!token) {
        setChecking(false)
        return
      }

      try {
        const response = await fetch(`${API_URL}/api/auth/me`, {
          headers: {
            Authorization: `Bearer ${token}`
          }
        })

        if (!response.ok) {
          sessionStorage.removeItem('facelog_access_token')

          if (!cancelled) {
            setToken(null)
          }
        }
      } catch {
        if (!cancelled) {
          setChecking(false)
        }
        return
      }

      if (!cancelled) {
        setChecking(false)
      }
    }

    verifySession()

    return () => {
      cancelled = true
    }
  }, [token])

  const handleLogin = (accessToken) => {
    sessionStorage.setItem('facelog_access_token', accessToken)
    setToken(accessToken)
  }

  const handleLogout = () => {
    sessionStorage.removeItem('facelog_access_token')
    setToken(null)
  }

  if (checking) {
    return (
      <div className="min-h-screen bg-zinc-950 flex items-center justify-center text-white">
        Checking administrator session...
      </div>
    )
  }

  return token
    ? <Dashboard onLogout={handleLogout} />
    : <Login onLogin={handleLogin} />
}

export default App
