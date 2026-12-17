import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useFetch } from '../../api/useFetch'
import Spinner from '../../components/Spinner'
import ErrorNote from '../../components/ErrorNote'
import StatusBadge from '../../components/StatusBadge'
import Pagination from '../../components/Pagination'
import { money, shortDate } from '../../utils/format'

const LIMIT = 10

export default function ProjectList() {
  const [page, setPage] = useState(1)
  const { data, loading, error } = useFetch('/projects/mine', { page, limit: LIMIT })

  return (
    <>
      <div className="page-head">
        <div><h1>My projects</h1><p className="muted">Everything you have posted.</p></div>
        <Link className="btn btn-primary" to="/client/projects/new">New project</Link>
      </div>
      {loading && <Spinner />}
      <ErrorNote error={error} />
      {data && data.data.length === 0 && (
        <div className="card center-text">
          <h2>No projects yet</h2>
          <p className="muted">Describe your idea and let the AI planner split it into paid steps.</p>
          <Link className="btn btn-primary" to="/client/projects/new">Plan your first project</Link>
        </div>
      )}
      {data && data.data.length > 0 && (
        <div className="list">
          {data.data.map((p) => (
            <Link key={p.id} to={`/client/projects/${p.id}`} className="card list-item">
              <div>
                <strong>{p.title}</strong>
                <div className="muted small">Posted {shortDate(p.createdAt)} · {p.requiredSkills.join(', ')}</div>
              </div>
              <div className="list-meta"><span>{money(p.totalBudget)}</span><StatusBadge status={p.status} /></div>
            </Link>
          ))}
          <Pagination page={data.page} limit={data.limit} total={data.total} onChange={setPage} />
        </div>
      )}
    </>
  )
}
