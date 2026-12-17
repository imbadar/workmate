import { useAuth } from '../context/AuthContext'
import { useFetch } from '../api/useFetch'
import Spinner from './Spinner'

// Shared frame for the three dashboards: greeting, loading and error handling
export default function DashboardShell({ path, subtitle, children }) {
  const { user } = useAuth()
  const { data, loading, error, reload } = useFetch(path)
  return (
    <>
      <h1>Hello, {user.fullName.split(' ')[0]}</h1>
      <p className="muted">{subtitle}</p>
      {loading && <Spinner />}
      {error && (
        <div className="alert alert-error">
          {error.message} <button className="btn btn-ghost" onClick={reload}>Try again</button>
        </div>
      )}
      {data && children(data.data)}
    </>
  )
}
