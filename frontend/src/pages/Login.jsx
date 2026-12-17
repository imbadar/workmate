import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { homePath, useAuth } from '../context/AuthContext'
import Field from '../components/Field'

export default function Login() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [form, setForm] = useState({ email: '', password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to={homePath(user.role)} replace />

  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value })

  async function submit(e) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      const loggedIn = await login(form.email.trim(), form.password)
      const back = location.state?.from?.pathname
      navigate(back?.startsWith(homePath(loggedIn.role)) ? back : homePath(loggedIn.role), { replace: true })
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="auth-page">
      <form className="card auth-card" onSubmit={submit}>
        <h1>Welcome back</h1>
        <p className="muted">Log in to your WorkMate workspace.</p>
        {error && <div className="alert alert-error" role="alert">{error}</div>}
        <Field label="Email">
          <input name="email" type="email" value={form.email} onChange={change} autoComplete="email" required />
        </Field>
        <Field label="Password">
          <input name="password" type="password" value={form.password} onChange={change}
                 autoComplete="current-password" required />
        </Field>
        <button className="btn btn-primary btn-block" disabled={busy}>{busy ? 'Logging in…' : 'Log in'}</button>
        <p className="muted center-text">New here? <Link to="/register">Create an account</Link></p>
      </form>
    </div>
  )
}
