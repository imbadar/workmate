import { Navigate, useLocation } from 'react-router-dom'
import { homePath, useAuth } from '../context/AuthContext'
import Spinner from './Spinner'

// Only lets the right role in: no login -> /login, wrong role -> that person's own workspace
export default function ProtectedRoute({ role, children }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <Spinner />
  if (!user) return <Navigate to="/login" replace state={{ from: location }} />
  if (user.role !== role) return <Navigate to={homePath(user.role)} replace />
  return children
}
