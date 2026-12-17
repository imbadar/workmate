import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useFetch } from '../../api/useFetch'
import ErrorNote from '../../components/ErrorNote'
import Pagination from '../../components/Pagination'
import Spinner from '../../components/Spinner'
import StatusBadge from '../../components/StatusBadge'
import { money, shortDate } from '../../utils/format'

export default function MyProposals() {
  const [page, setPage] = useState(1)
  const { data, loading, error } = useFetch('/proposals/mine', { page, limit: 10 })
  return (
    <>
      <h1>My proposals</h1>
      <p className="muted">Where each application stands.</p>
      {loading && !data && <Spinner />}
      <ErrorNote error={error} />
      {data?.data.length === 0 && (
        <div className="card center-text"><p className="muted">You have not applied yet.</p>
          <Link className="btn btn-primary" to="/freelancer/browse">Find work</Link></div>
      )}
      <div className="list">
        {data?.data.map((x) => {
          const target = x.status === 'accepted' ? `/freelancer/work/${x.projectId}` : x.project.status === 'open' ? `/freelancer/browse/${x.projectId}` : null
          const body = (
            <>
              <div><strong>{x.project.title}</strong>
                <div className="muted small">Sent {shortDate(x.createdAt)} · bid {money(x.bidAmount)} · match {x.aiMatchScore}/100</div></div>
              <StatusBadge status={x.status} />
            </>
          )
          // Only link to pages this Freelancer is allowed to open
          return target
            ? <Link key={x.id} to={target} className="card list-item">{body}</Link>
            : <div key={x.id} className="card list-item">{body}</div>
        })}
        {data && <Pagination page={data.page} limit={data.limit} total={data.total} onChange={setPage} />}
      </div>
    </>
  )
}
