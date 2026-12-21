
import { useState } from 'react'
import { loginUser } from '../services/auth'

function Login({ onLoginSuccess, onShowRegister }) {
  const [credentials, setCredentials] = useState({
    username_or_email: '',
    password: ''
  })

  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleChange = (e) => {
    setCredentials({
      ...credentials,
      [e.target.name]: e.target.value
    })
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)

    try {
      const data = await loginUser(credentials)

      sessionStorage.setItem('access_token', data.access_token)

      onLoginSuccess(data.access_token)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-container">
      <div className="auth-card">
        <h1>SecureDevOps</h1>
        <h2>Welcome Back</h2>
        <p>Sign in to access your secure workspace.</p>

        <form onSubmit={handleSubmit}>
          <label>Username or Email</label>
          <input
            type="text"
            name="username_or_email"
            value={credentials.username_or_email}
            onChange={handleChange}
            required
          />

          <label>Password</label>
          <input
            type="password"
            name="password"
            value={credentials.password}
            onChange={handleChange}
            required
          />

          {error && <p className="auth-error">{error}</p>}

          <button type="submit" disabled={loading}>
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        <p>
          Don't have an account?{' '}
          <button type="button" onClick={onShowRegister}>
            Register
          </button>
        </p>
      </div>
    </div>
  )
}

export default Login
