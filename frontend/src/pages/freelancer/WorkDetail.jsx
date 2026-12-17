import { Link, useParams } from 'react-router-dom'
import { useFetch } from '../../api/useFetch'
import ErrorNote from '../../components/ErrorNote'
import Spinner from '../../components/Spinner'
import StatusBadge from '../../components/StatusBadge'
import { money, shortDate } from '../../utils/format'
import FreelancerStep from './FreelancerStep'

export default function WorkDetail() {
  const { projectId } = useParams()
  const project = useFetch(`/projects/${projectId}`)
  const disputes = useFetch('/disputes', { limit: 50 })
  const reload = () => { project.reload(); disputes.reload() }

  if (project.loading && !project.data) return <Spinner />
  if (project.error) return <><Link to="/freelancer/work">← My work</Link><ErrorNote error={project.error} /></>
  const p = project.data.data

  return (
    <div className="stack">
      <Link to="/freelancer/work">← My work</Link>
      <div className="card">
        <div className="page-head">
          <div><h1>{p.title}</h1><p className="muted small">Hired {shortDate(p.createdAt)}</p></div>
          <div className="list-meta"><strong>{money(p.totalBudget)}</strong><StatusBadge status={p.status} /></div>
        </div>
        {p.aiSummary && <p>{p.aiSummary}</p>}
        {p.status === 'cancelled' && <div className="alert alert-info">This project was cancelled.</div>}
        {p.status === 'completed' && <div className="alert alert-info">All steps are approved. This project is complete.</div>}
      </div>
      <div className="card">
        <div className="page-head"><h2>Your steps</h2><button className="btn btn-ghost" onClick={reload}>↻ Refresh</button></div>
        <div className="stack">
          {p.milestones.map((m) => (
            <FreelancerStep key={m.id} step={m} project={p} onChanged={reload}
                            dispute={disputes.data?.data.find((d) => d.milestoneId === m.id)} />
          ))}
        </div>
      </div>
    </div>
  )
}
