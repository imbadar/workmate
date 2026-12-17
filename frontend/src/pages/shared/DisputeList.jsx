import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useFetch } from '../../api/useFetch'
import { useAuth } from '../../context/AuthContext'
import ErrorNote from '../../components/ErrorNote'
import Pagination from '../../components/Pagination'
import Spinner from '../../components/Spinner'
import StatusBadge from '../../components/StatusBadge'
import { label, shortDate } from '../../utils/format'

export default function DisputeList() {
  const { user } = useAuth()
  const [page, setPage] = useState(1)
  const [status, setStatus] = useState('')
  const { data, loading, error } = useFetch('/disputes', { status, page, limit: 10 })
  return (
    <>
      <h1>Disputes</h1>
      <p className="muted">Cases where a step could not be settled between the Client and the Freelancer.</p>
      <select aria-label="Filter by status" value={status} style={{ maxWidth: 220, marginBottom: '1rem' }}
              onChange={(e) => { setStatus(e.target.value); setPage(1) }}>
        <option value="">All cases</option>
        <option value="open">Open</option>
        <option value="under_review">Under review</option>
        <option value="resolved">Resolved</option>
      </select>
      {loading && !data && <Spinner />}
      <ErrorNote error={error} />
      {data?.data.length === 0 && <div className="card muted">No disputes. That is a good sign.</div>}
      <div className="list">
        {data?.data.map((d) => (
          <Link key={d.id} to={`/${user.role}/disputes/${d.id}`} className="card list-item">
            <div><strong>{label(d.triggerReason)}</strong><div className="muted small">Opened {shortDate(d.createdAt)}</div></div>
            <div className="list-meta">{d.reviewerId === null && <span className="muted small">waiting for a Reviewer</span>}
              {user.role === 'reviewer' && d.reviewerId === user.id && <span className="muted small">assigned to you</span>}<StatusBadge status={d.status} /></div>
          </Link>
        ))}
        {data && <Pagination page={data.page} limit={data.limit} total={data.total} onChange={setPage} />}
      </div>
    </>
  )
}
