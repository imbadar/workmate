import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useFetch } from '../../api/useFetch'
import ErrorNote from '../../components/ErrorNote'
import Pagination from '../../components/Pagination'
import Spinner from '../../components/Spinner'
import StatusBadge from '../../components/StatusBadge'
import { money } from '../../utils/format'

export default function MyWork() {
  const [page, setPage] = useState(1)
  const { data, loading, error } = useFetch('/projects/mine', { page, limit: 10 })
  return (
    <>
      <h1>My work</h1>
      <p className="muted">Projects where you were hired.</p>
      {loading && !data && <Spinner />}
      <ErrorNote error={error} />
      {data?.data.length === 0 && <div className="card muted">Nothing yet. When a Client hires you, the project appears here.</div>}
      <div className="list">
        {data?.data.map((p) => (
          <Link key={p.id} to={`/freelancer/work/${p.id}`} className="card list-item">
            <strong>{p.title}</strong>
            <div className="list-meta"><span>{money(p.totalBudget)}</span><StatusBadge status={p.status} /></div>
          </Link>
        ))}
        {data && <Pagination page={data.page} limit={data.limit} total={data.total} onChange={setPage} />}
      </div>
    </>
  )
}
