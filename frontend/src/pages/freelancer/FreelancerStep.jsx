import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api/client'
import { useAction } from '../../api/useAction'
import { useAuth } from '../../context/AuthContext'
import ErrorNote from '../../components/ErrorNote'
import StatusBadge from '../../components/StatusBadge'
import { dateTime, feeOf, isPast, money, shortDate } from '../../utils/format'

const WAIT_DAYS = 7

// One step of a project the Freelancer was hired for
export default function FreelancerStep({ step: m, project, dispute, onChanged }) {
  const { refreshUser } = useAuth()
  const [form, setForm] = useState({ submissionUrl: '', submissionNotes: '' })
  const [escalating, setEscalating] = useState(false)
  const [statement, setStatement] = useState('')

  const done = async () => { setEscalating(false); await refreshUser(); onChanged() }
  const submit = useAction(async () => {
    await api.post(`/milestones/${m.id}/submit`, { submissionUrl: form.submissionUrl.trim(), submissionNotes: form.submissionNotes.trim() })
    setForm({ submissionUrl: '', submissionNotes: '' })
    await done()
  })
  const escalate = useAction(async () => { await api.post(`/milestones/${m.id}/escalate`, { statement: statement.trim() }); await done() })

  const earlierApproved = project.milestones.filter((s) => s.stepOrder < m.stepOrder).every((s) => s.status === 'approved')
  const canSubmit = m.status === 'funded_active' || m.status === 'revision_requested'
  const waitedLong = m.status === 'submitted' && m.submittedAt && Date.now() - new Date(m.submittedAt) >= WAIT_DAYS * 86400000
  const canEscalate = m.status === 'revision_requested' || waitedLong
  const late = isPast(m.dueDate)
  const net = Number(m.amount) - feeOf(m.amount)

  return (
    <div className="step">
      <div className="step-head">
        <strong>Step {m.stepOrder}: {m.title}</strong>
        <div className="list-meta"><span>{money(m.amount)}</span><StatusBadge status={m.status} /></div>
      </div>
      <p className="muted small">{m.deliverableCriteria}</p>
      <p className="muted small">Due {shortDate(m.dueDate)}{late && canSubmit && <strong className="late"> · overdue</strong>}</p>

      {m.status === 'locked' && (
        <p className="muted small">{earlierApproved && project.status === 'in_progress'
          ? 'Waiting for the Client to lock the payment. Start once it is locked.'
          : 'Locked until the earlier steps are approved.'}</p>
      )}

      {m.status === 'revision_requested' && (
        <div className="alert alert-info"><strong>The Client asked for changes:</strong> {m.revisionFeedback}
          <div className="small">One more rejection sends this step to a Quality Reviewer.</div></div>
      )}

      {canSubmit && (
        <div className="panel">
          <p className="small"><strong>{money(m.amount)}</strong> is locked for this step. You will receive <strong>{money(net)}</strong> after the 8% platform fee.</p>
          {late && <p className="small late">The due date has passed. Late delivery lowers your on-time rate.</p>}
          <label className="field"><span className="field-label">Link to your work</span>
            <input value={form.submissionUrl} placeholder="https://github.com/you/project" onChange={(e) => setForm({ ...form, submissionUrl: e.target.value })} />
            <span className="hint">A GitHub repository, pull request or live site</span>
          </label>
          <label className="field"><span className="field-label">Notes for the Client (optional)</span>
            <textarea rows={3} value={form.submissionNotes} onChange={(e) => setForm({ ...form, submissionNotes: e.target.value })} />
          </label>
          <ErrorNote error={submit.error} />
          <button className="btn btn-primary" disabled={submit.busy || !form.submissionUrl.trim()} onClick={() => submit.run()}>
            {submit.busy ? 'Submitting…' : m.status === 'revision_requested' ? 'Submit the revised work' : 'Submit work'}
          </button>
        </div>
      )}

      {m.status === 'submitted' && (
        <div className="panel">
          <p className="small">Submitted {dateTime(m.submittedAt)}. Waiting for the Client to review.</p>
          <p><a href={m.submissionUrl} target="_blank" rel="noopener noreferrer">{m.submissionUrl}</a></p>
        </div>
      )}

      {canEscalate && (
        <div className="panel">
          {!escalating ? (
            <button className="btn btn-ghost" onClick={() => setEscalating(true)}>
              {m.status === 'revision_requested' ? 'I disagree with the feedback: ask a Reviewer' : `No answer for ${WAIT_DAYS} days: ask a Reviewer`}
            </button>
          ) : (
            <>
              <label className="field"><span className="field-label">Your statement</span>
                <textarea rows={3} value={statement} onChange={(e) => setStatement(e.target.value)} />
              </label>
              <div className="row">
                <button className="btn btn-primary" disabled={escalate.busy || !statement.trim()} onClick={() => escalate.run()}>Open dispute</button>
                <button className="btn btn-ghost" onClick={() => setEscalating(false)}>Back</button>
              </div>
            </>
          )}
          <ErrorNote error={escalate.error} />
        </div>
      )}

      {m.status === 'disputed' && (
        <p className="small">In dispute. {dispute ? <Link to={`/freelancer/disputes/${dispute.id}`}>Open the case</Link> : 'A Reviewer will decide.'}</p>
      )}
      {m.status === 'approved' && <p className="small">Approved {shortDate(m.approvedAt)}. You received the payment.</p>}
      {m.status === 'refunded' && <p className="small">A Reviewer refunded this step to the Client.</p>}
    </div>
  )
}
