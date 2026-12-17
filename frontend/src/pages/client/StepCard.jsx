import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api/client'
import { useAction } from '../../api/useAction'
import { useAuth } from '../../context/AuthContext'
import DepositForm from '../../components/DepositForm'
import ErrorNote from '../../components/ErrorNote'
import StatusBadge from '../../components/StatusBadge'
import { dateTime, feeOf, isPast, money, shortDate } from '../../utils/format'

// One step of a project, with the actions the Client can take on it right now
export default function StepCard({ step: m, project, dispute, onChanged }) {
  const { user, refreshUser } = useAuth()
  const [panel, setPanel] = useState(null) // 'approve' | 'reject' | 'escalate'
  const [text, setText] = useState('')
  const [newDue, setNewDue] = useState('')

  const done = async () => { setPanel(null); setText(''); await refreshUser(); onChanged() }
  const fund = useAction(async () => {
    await api.post(`/milestones/${m.id}/fund`, newDue ? { dueDate: new Date(`${newDue}T23:59:00`).toISOString() } : {})
    await done()
  })
  const approve = useAction(async () => { await api.post(`/milestones/${m.id}/approve`); await done() })
  const reject = useAction(async () => { await api.post(`/milestones/${m.id}/reject`, { reason: text.trim() }); await done() })
  const escalate = useAction(async () => { await api.post(`/milestones/${m.id}/escalate`, { statement: text.trim() }); await done() })

  const earlierApproved = project.milestones.filter((s) => s.stepOrder < m.stepOrder).every((s) => s.status === 'approved')
  const canFund = project.status === 'in_progress' && m.status === 'locked' && earlierApproved
  const working = m.status === 'funded_active' || m.status === 'revision_requested'
  const late = isPast(m.dueDate)
  const shortfall = Math.max(0, Math.round((Number(m.amount) - Number(user.walletBalance)) * 100) / 100)
  const secondStrike = m.rejectionCount === 1

  return (
    <div className="step">
      <div className="step-head">
        <strong>Step {m.stepOrder}: {m.title}</strong>
        <div className="list-meta"><span>{money(m.amount)}</span><StatusBadge status={m.status} /></div>
      </div>
      <p className="muted small">{m.deliverableCriteria}</p>
      <p className="muted small">Due {shortDate(m.dueDate)}{late && working && <strong className="late"> · overdue</strong>}</p>

      {canFund && (
        <div className="panel">
          {shortfall > 0 ? (
            <>
              <p>Your wallet has {money(user.walletBalance)}. Add <strong>{money(shortfall)}</strong> more to lock this step.</p>
              <DepositForm projectId={project.id} defaultAmount={shortfall} />
            </>
          ) : (
            <>
              {late && (
                <label className="field"><span className="field-label">New due date (the old one has passed)</span>
                  <input type="date" value={newDue} onChange={(e) => setNewDue(e.target.value)} style={{ maxWidth: 200 }} />
                </label>
              )}
              <button className="btn btn-primary" disabled={fund.busy || (late && !newDue)} onClick={() => fund.run()}>
                {fund.busy ? 'Locking…' : `Lock ${money(m.amount)} for this step`}
              </button>
              <p className="hint">The money stays locked until you approve the work or a Reviewer decides.</p>
            </>
          )}
          <ErrorNote error={fund.error} />
        </div>
      )}
      {m.status === 'locked' && !canFund && project.status === 'in_progress' && (
        <p className="muted small">Locked until the earlier steps are approved.</p>
      )}

      {m.status === 'funded_active' && <p className="small">Payment locked. Waiting for the Freelancer to deliver.</p>}
      {m.status === 'revision_requested' && (
        <p className="small">Revision requested. Waiting for the Freelancer.<br />Your feedback: <em>{m.revisionFeedback}</em></p>
      )}

      {m.status === 'submitted' && (
        <div className="panel">
          <p className="small">Submitted {dateTime(m.submittedAt)}</p>
          <p><a href={m.submissionUrl} target="_blank" rel="noopener noreferrer">{m.submissionUrl}</a></p>
          {m.submissionNotes && <p className="pre small">{m.submissionNotes}</p>}
          {m.rejectionCount > 0 && <p className="small">Earlier feedback: <em>{m.revisionFeedback}</em></p>}
          {panel === null && (
            <div className="row">
              <button className="btn btn-primary" onClick={() => setPanel('approve')}>Approve and release payment</button>
              <button className="btn btn-ghost" onClick={() => setPanel('reject')}>{secondStrike ? 'Reject' : 'Request revision'}</button>
            </div>
          )}
          {panel === 'approve' && (
            <div className="alert alert-info">
              Pay {money(m.amount)}? The Freelancer receives <strong>{money(Number(m.amount) - feeOf(m.amount))}</strong> after
              the 8% platform fee ({money(feeOf(m.amount))}).
              <div className="row">
                <button className="btn btn-primary" disabled={approve.busy} onClick={() => approve.run()}>{approve.busy ? 'Paying…' : 'Yes, approve'}</button>
                <button className="btn btn-ghost" onClick={() => setPanel(null)}>Back</button>
              </div>
            </div>
          )}
          {panel === 'reject' && (
            <div>
              {secondStrike && <div className="alert alert-error">This is the second rejection. A Quality Reviewer will take over and decide who is right.</div>}
              <label className="field"><span className="field-label">What is wrong? (at least 20 characters)</span>
                <textarea rows={3} value={text} onChange={(e) => setText(e.target.value)} />
              </label>
              <div className="row">
                <button className="btn btn-primary" disabled={reject.busy || text.trim().length < 20} onClick={() => reject.run()}>
                  {reject.busy ? 'Sending…' : secondStrike ? 'Reject and open a dispute' : 'Send revision request'}
                </button>
                <button className="btn btn-ghost" onClick={() => setPanel(null)}>Back</button>
              </div>
            </div>
          )}
          <ErrorNote error={approve.error || reject.error} />
        </div>
      )}

      {working && late && (
        <div className="panel">
          {panel !== 'escalate' ? (
            <button className="btn btn-ghost" onClick={() => setPanel('escalate')}>Deadline missed? Escalate to a Reviewer</button>
          ) : (
            <>
              <label className="field"><span className="field-label">Your statement</span>
                <textarea rows={3} value={text} onChange={(e) => setText(e.target.value)} />
              </label>
              <div className="row">
                <button className="btn btn-primary" disabled={escalate.busy || !text.trim()} onClick={() => escalate.run()}>Open dispute</button>
                <button className="btn btn-ghost" onClick={() => setPanel(null)}>Back</button>
              </div>
            </>
          )}
          <ErrorNote error={escalate.error} />
        </div>
      )}

      {m.status === 'disputed' && (
        <p className="small">In dispute. {dispute ? <Link to={`/client/disputes/${dispute.id}`}>Open the case</Link> : 'A Reviewer will decide.'}</p>
      )}
      {m.status === 'approved' && <p className="small">Approved {shortDate(m.approvedAt)}. Payment released.</p>}
      {m.status === 'refunded' && <p className="small">A Reviewer refunded this step to you.</p>}
    </div>
  )
}
