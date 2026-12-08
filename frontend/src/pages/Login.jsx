import { useState } from 'react'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8001'

function Login({ onLogin }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (event) => {
    event.preventDefault()

    setError('')
    setLoading(true)

    try {
      const body = new URLSearchParams({
        username: username.trim(),
        password
      })

      const response = await fetch(`${API_URL}/api/auth/login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded'
        },
        body
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof data.detail === 'string'
            ? data.detail
            : 'Login failed.'
        )
      }

      if (!data.access_token) {
        throw new Error('The server did not return an access token.')
      }

      onLogin(data.access_token)
    } catch (err) {
      setError(err.message || 'Unable to connect to the backend.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-zinc-950 flex items-center justify-center px-4">
      <div className="w-full max-w-md bg-zinc-900 p-8 rounded-2xl border border-zinc-800">
        <h1 className="text-3xl font-bold text-blue-500 text-center">
          FaceLog AI
        </h1>

        <h2 className="text-2xl font-semibold text-white text-center mt-6">
          Welcome Back
        </h2>

        <p className="text-zinc-400 text-center mt-2">
          Administrator Login
        </p>

        <form className="mt-8" onSubmit={handleSubmit}>
          <label className="text-zinc-300 block mb-2">
            Admin Username
          </label>

          <input
            type="text"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            placeholder="Enter admin username"
            autoComplete="username"
            required
            className="w-full bg-zinc-800 text-white border border-zinc-700 rounded-lg p-3 outline-none focus:border-blue-500"
          />

          <label className="text-zinc-300 block mt-5 mb-2">
            Password
          </label>

          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            placeholder="Enter password"
            autoComplete="current-password"
            required
            className="w-full bg-zinc-800 text-white border border-zinc-700 rounded-lg p-3 outline-none focus:border-blue-500"
          />

          {error && (
            <p className="text-red-400 text-sm mt-4" role="alert">
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full mt-6 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white font-semibold rounded-lg p-3"
          >
            {loading ? 'Signing in...' : 'Login'}
          </button>
        </form>

        <p className="text-zinc-500 text-xs text-center mt-6">
          Authorized administrators only.
        </p>
      </div>
    </div>
  )
}

export default Login
