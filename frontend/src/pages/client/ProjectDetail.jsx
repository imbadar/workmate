import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../../api/client'
import { useAction } from '../../api/useAction'
import { useFetch } from '../../api/useFetch'
import Spinner from '../../components/Spinner'
import ErrorNote from '../../components/ErrorNote'
import StatusBadge from '../../components/StatusBadge'
import DepositForm from '../../components/DepositForm'
import StepCard from './StepCard'
import { money, shortDate } from '../../utils/format'

function Proposal({ p, project, onChanged }) {
  const [confirming, setConfirming] = useState(false)
  const shortlist = useAction(async () => { await api.patch(`/proposals/${p.id}/shortlist`); onChanged() })
  const hire = useAction(async () => { await api.post(`/proposals/${p.id}/accept`); onChanged() })
  const wanted = new Set(project.requiredSkills.map((s) => s.toLowerCase()))
  const canAct = project.status === 'open' && (p.status === 'pending' || p.status === 'shortlisted')

  return (
    <div className="card proposal">
      <div className="proposal-top">
        <div>
          <strong>{p.freelancer.fullName}</strong> <StatusBadge status={p.status} />
          <div className="muted small">
            {p.freelancer.onTimeRate}% on time · {p.freelancer.completedCount} steps completed · ${p.freelancer.hourlyRate}/h
          </div>
        </div>
        <div className="score-box" title="50% skills, 30% on-time rate, 20% bid">
          <strong>{p.aiMatchScore}</strong><span className="muted small">/100 match</span>
          <div className="score"><div className="score-bar" style={{ width: `${p.aiMatchScore}%` }} /></div>
        </div>
      </div>
      <div className="chips">
        {p.freelancer.skills.map((s) => <span key={s} className={`tag ${wanted.has(s.toLowerCase()) ? 'tag-match' : ''}`}>{s}</span>)}
      </div>
      <p className="small">Bid <strong>{money(p.bidAmount)}</strong> (budget {money(project.totalBudget)}) · {p.estimatedDays} days</p>
      <details><summary className="small">Cover letter</summary><p className="pre">{p.coverLetter}</p></details>
      <ErrorNote error={shortlist.error || hire.error} />
      {canAct && !confirming && (
        <div className="row">
          {p.status === 'pending' && <button className="btn btn-ghost" disabled={shortlist.busy} onClick={() => shortlist.run()}>Shortlist</button>}
          <button className="btn btn-primary" onClick={() => setConfirming(true)}>Hire</button>
        </div>
      )}
      {canAct && confirming && (
        <div className="alert alert-info">
          Hire {p.freelancer.fullName} for <strong>{money(p.bidAmount)}</strong>? The other proposals will be declined and the
          step amounts will be scaled to this bid.
          <div className="row">
            <button className="btn btn-primary" disabled={hire.busy} onClick={() => hire.run()}>{hire.busy ? 'Hiring…' : 'Yes, hire'}</button>
            <button className="btn btn-ghost" onClick={() => setConfirming(false)}>Cancel</button>
          </div>
        </div>
      )}
    </div>
  )
}

export default function ProjectDetail() {
  const { projectId } = useParams()
  const project = useFetch(`/projects/${projectId}`)
  const proposals = useFetch(`/projects/${projectId}/proposals`)
  const disputes = useFetch('/disputes', { limit: 50 })
  const [confirmCancel, setConfirmCancel] = useState(false)
  const reload = () => { project.reload(); proposals.reload(); disputes.reload() }
  const cancel = useAction(async () => { await api.patch(`/projects/${projectId}/cancel`); setConfirmCancel(false); reload() })

  if (project.loading && !project.data) return <Spinner />
  if (project.error) return <><Link to="/client/projects">← My projects</Link><ErrorNote error={project.error} /></>
  const p = project.data.data
  const hired = proposals.data?.data.find((x) => x.status === 'accepted')

  return (
    <div className="stack">
      <Link to="/client/projects">← My projects</Link>
      <div className="card">
        <div className="page-head">
          <div><h1>{p.title}</h1><p className="muted small">Posted {shortDate(p.createdAt)}</p></div>
          <div className="list-meta"><strong>{money(p.totalBudget)}</strong><StatusBadge status={p.status} /></div>
        </div>
        {p.aiSummary && <p>{p.aiSummary}</p>}
        <div className="chips">{p.requiredSkills.map((s) => <span key={s} className="tag">{s}</span>)}</div>
        {hired && <p>Hired Freelancer: <strong>{hired.freelancer.fullName}</strong></p>}
        <ErrorNote error={cancel.error} />
        {p.status === 'open' && !confirmCancel && <button className="btn btn-ghost" onClick={() => setConfirmCancel(true)}>Cancel project</button>}
        {p.status === 'open' && confirmCancel && (
          <div className="alert alert-info">Cancel this project? Pending proposals will be declined.
            <div className="row">
              <button className="btn btn-primary" disabled={cancel.busy} onClick={() => cancel.run()}>Yes, cancel it</button>
              <button className="btn btn-ghost" onClick={() => setConfirmCancel(false)}>Keep project</button>
            </div>
          </div>
        )}
      </div>

      <div className="card">
        <div className="page-head">
          <h2>Steps</h2>
          <button className="btn btn-ghost" onClick={reload}>↻ Refresh</button>
        </div>
        {p.status === 'in_progress' && (
          <details className="panel"><summary>Add funds to your wallet</summary><DepositForm projectId={p.id} onDone={reload} /></details>
        )}
        <div className="stack">
          {p.milestones.map((m) => (
            <StepCard key={m.id} step={m} project={p} onChanged={reload}
                      dispute={disputes.data?.data.find((d) => d.milestoneId === m.id)} />
          ))}
        </div>
      </div>

      <h2>Proposals {proposals.data && `(${proposals.data.data.length})`}</h2>
      {proposals.loading && !proposals.data && <Spinner />}
      <ErrorNote error={proposals.error} />
      {proposals.data?.data.length === 0 && <div className="card muted">No proposals yet. Freelancers will appear here, best match first.</div>}
      {proposals.data?.data.map((x) => <Proposal key={x.id} p={x} project={p} onChanged={reload} />)}
    </div>
  )
}
