import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { homePath, useAuth } from '../context/AuthContext'
import Field from '../components/Field'

const ROLES = [
  { value: 'client', title: 'Client', text: 'Post projects and hire' },
  { value: 'freelancer', title: 'Freelancer', text: 'Find work and get paid' },
  { value: 'reviewer', title: 'Quality Reviewer', text: 'Settle disputes (invite only)' },
]

export default function Register() {
  const { user, register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({
    role: 'client', fullName: '', email: '', password: '', skills: '', hourlyRate: '', inviteCode: '',
  })
  const [errors, setErrors] = useState({}) // field name -> message
  const [general, setGeneral] = useState('')
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to={homePath(user.role)} replace />

  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value })
  const needsSkills = form.role !== 'client'

  async function submit(e) {
    e.preventDefault()
    setErrors({})
    setGeneral('')
    setBusy(true)
    const payload = { role: form.role, fullName: form.fullName, email: form.email.trim(), password: form.password }
    if (needsSkills) payload.skills = form.skills.split(',').map((s) => s.trim()).filter(Boolean)
    if (form.role === 'freelancer' && form.hourlyRate !== '') payload.hourlyRate = Number(form.hourlyRate)
    if (form.role === 'reviewer') payload.inviteCode = form.inviteCode
    try {
      const created = await register(payload)
      navigate(homePath(created.role), { replace: true })
    } catch (err) {
      if (err.code === 'VALIDATION_ERROR' && err.details.length) {
        const byField = {}
        err.details.forEach((d) => { byField[d.field.split('.')[0]] = d.message })
        setErrors(byField)
      } else {
        setGeneral(err.message)
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="auth-page">
      <form className="card auth-card wide" onSubmit={submit}>
        <h1>Create your account</h1>
        <div className="role-picker" role="radiogroup" aria-label="Account type">
          {ROLES.map((r) => (
            <label key={r.value} className={`role-option ${form.role === r.value ? 'selected' : ''}`}>
              <input type="radio" name="role" value={r.value} checked={form.role === r.value} onChange={change} />
              <strong>{r.title}</strong>
              <span className="muted small">{r.text}</span>
            </label>
          ))}
        </div>
        {general && <div className="alert alert-error" role="alert">{general}</div>}
        <Field label="Full name" error={errors.fullName}>
          <input name="fullName" value={form.fullName} onChange={change} autoComplete="name" required />
        </Field>
        <Field label="Email" error={errors.email}>
          <input name="email" type="email" value={form.email} onChange={change} autoComplete="email" required />
        </Field>
        <Field label="Password" error={errors.password} hint="At least 8 characters">
          <input name="password" type="password" value={form.password} onChange={change}
                 autoComplete="new-password" required />
        </Field>
        {needsSkills && (
          <Field label="Skills" error={errors.skills} hint="Separate with commas, e.g. React, Python, UI/UX Design">
            <input name="skills" value={form.skills} onChange={change} required={form.role === 'reviewer'} />
          </Field>
        )}
        {form.role === 'freelancer' && (
          <Field label="Hourly rate ($)" error={errors.hourlyRate}>
            <input name="hourlyRate" type="number" min="0" step="0.01" value={form.hourlyRate} onChange={change} />
          </Field>
        )}
        {form.role === 'reviewer' && (
          <Field label="Invite code" error={errors.inviteCode} hint="Given to you by the platform team">
            <input name="inviteCode" value={form.inviteCode} onChange={change} required />
          </Field>
        )}
        <button className="btn btn-primary btn-block" disabled={busy}>
          {busy ? 'Creating account…' : 'Create account'}
        </button>
        <p className="muted center-text">Already registered? <Link to="/login">Log in</Link></p>
      </form>
    </div>
  )
}
