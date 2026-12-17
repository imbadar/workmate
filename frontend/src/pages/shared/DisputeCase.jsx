import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../../api/client'
import { useAction } from '../../api/useAction'
import { useFetch } from '../../api/useFetch'
import { useAuth } from '../../context/AuthContext'
import ErrorNote from '../../components/ErrorNote'
import Spinner from '../../components/Spinner'
import StatusBadge from '../../components/StatusBadge'
import { dateTime, money } from '../../utils/format'

const REASONS = {
  max_rejections_reached: 'The work was rejected twice',
  deadline_missed: 'A deadline was missed',
  manual_escalation: 'Escalated by the Freelancer',
}
const DECISIONS = {
  pending: 'Waiting for a decision',
  release_to_freelancer: 'Payment released to the Freelancer',
  refund_to_client: 'Money refunded to the Client',
  split_50_50: 'Money split 50/50',
}

// The box a party uses to write their statement. It starts with their current statement.
function StatementEditor({ dispute, isClient, onSaved }) {
  const own = isClient ? dispute.clientStatement : dispute.freelancerStatement
  const [statement, setStatement] = useState(own === 'Awaiting client statement.' ? '' : own)
  const save = useAction(async () => {
    await api.patch(`/disputes/${dispute.id}/statement`, { statement: statement.trim() })
    onSaved()
  })
  return (
    <div className="card">
      <h2>Your statement</h2>
      <textarea aria-label="Your statement" rows={4} value={statement} onChange={(e) => setStatement(e.target.value)} />
      <p className="hint">You can edit this until the Reviewer starts the review.</p>
      <ErrorNote error={save.error} />
      <button className="btn btn-primary" disabled={save.busy || !statement.trim()} onClick={() => save.run()}>Save statement</button>
    </div>
  )
}

// The case file. Both parties can add their statement until the Reviewer starts the review.
// `actions` lets the Reviewer screen add its own buttons later.
export default function DisputeCase({ actions }) {
  const { disputeId } = useParams()
  const { user } = useAuth()
  const { data, loading, error, reload } = useFetch(`/disputes/${disputeId}`)
  const d = data?.data
  const isClient = d && user.id === d.clientId
  const isParty = d && (isClient || user.id === d.freelancerId)

  if (loading && !d) return <Spinner />
  if (error) return <ErrorNote error={error} />
  const m = d.milestone

  return (
    <div className="stack">
      <Link to={`/${user.role}/disputes`}>← Disputes</Link>
      <div className="card">
        <div className="page-head">
          <div><h1>{d.project.title}</h1><p className="muted">Step {m.stepOrder}: {m.title} · {money(m.amount)}</p></div>
          <StatusBadge status={d.status} />
        </div>
        <p><strong>Why a Reviewer is needed:</strong> {REASONS[d.triggerReason]}.</p>
        <p className="small muted">Opened {dateTime(d.createdAt)} · Client: {d.client.fullName} · Freelancer: {d.freelancer.fullName}</p>
      </div>

      <div className="card">
        <h2>What the step required</h2>
        <p>{m.deliverableCriteria}</p>
        <h2>What was delivered</h2>
        {m.submissionUrl ? <p><a href={m.submissionUrl} target="_blank" rel="noopener noreferrer">{m.submissionUrl}</a></p> : <p className="muted">Nothing was submitted.</p>}
        {m.submissionNotes && <p className="pre small">{m.submissionNotes}</p>}
        {m.revisionFeedback && <p className="small">Latest feedback from the Client: <em>{m.revisionFeedback}</em></p>}
      </div>

      <div className="two-cols">
        <div className="card"><h2>Client's statement</h2><p className="pre">{d.clientStatement}</p></div>
        <div className="card"><h2>Freelancer's statement</h2><p className="pre">{d.freelancerStatement || <span className="muted">Nothing yet.</span>}</p></div>
      </div>

      {isParty && d.status === 'open' && <StatementEditor dispute={d} isClient={isClient} onSaved={reload} />}
      {isParty && d.status === 'under_review' && <div className="alert alert-info">A Reviewer is reading this case. Statements are now closed.</div>}

      {d.status === 'resolved' && (
        <div className="card">
          <h2>Verdict</h2>
          <p><strong>{DECISIONS[d.decision]}</strong> · {dateTime(d.resolvedAt)}</p>
          <p className="pre">{d.reviewerVerdictNotes}</p>
        </div>
      )}
      {actions?.(d, reload)}
    </div>
  )
}
