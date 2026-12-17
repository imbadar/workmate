import { useState } from 'react'
import { api } from '../../api/client'
import { useAction } from '../../api/useAction'
import { useAuth } from '../../context/AuthContext'
import ErrorNote from '../../components/ErrorNote'
import { feeOf, money } from '../../utils/format'

// What each decision would do to the money, for a step worth `amount` (preview only: the server does the real maths)
function outcomes(amount) {
  const half = Math.round((amount / 2) * 100) / 100
  const pay = (x) => x - feeOf(x)
  return {
    release_to_freelancer: { title: 'Release to the Freelancer', text: `Freelancer receives ${money(pay(amount))} (after the 8% fee). Step approved.`, needsWork: true },
    split_50_50: { title: 'Split 50/50', text: `Client gets ${money(amount - half)} back. Freelancer receives ${money(pay(half))}. Step approved.`, needsWork: true },
    refund_to_client: { title: 'Refund to the Client', text: `Client gets ${money(amount)} back. Step refunded and the project is cancelled.`, needsWork: false },
  }
}

// The Reviewer's buttons on a case file: take the case, then give the binding verdict
export default function ReviewerActions({ dispute: d, onChanged }) {
  const { user } = useAuth()
  const [decision, setDecision] = useState('')
  const [notes, setNotes] = useState('')
  const [confirming, setConfirming] = useState(false)
  const start = useAction(async () => { await api.patch(`/disputes/${d.id}/start-review`); onChanged() })
  const verdict = useAction(async () => {
    await api.post(`/disputes/${d.id}/verdict`, { decision, reviewerVerdictNotes: notes.trim() })
    onChanged()
  })

  const mine = d.reviewerId === user.id
  if (d.status === 'open' && (d.reviewerId === null || mine)) {
    return (
      <div className="card">
        <h2>Take this case</h2>
        <p className="muted">Starting the review closes the statements, so read what both sides wrote first.</p>
        <ErrorNote error={start.error} />
        <button className="btn btn-primary" disabled={start.busy} onClick={() => start.run()}>
          {start.busy ? 'Starting…' : 'Start review'}
        </button>
      </div>
    )
  }
  if (d.status !== 'under_review' || !mine) return null

  const options = outcomes(Number(d.milestone.amount))
  const hasWork = Boolean(d.milestone.submissionUrl)
  return (
    <div className="card">
      <h2>Your verdict</h2>
      <p className="muted">The decision is final. It moves the money immediately.</p>
      {!hasWork && <div className="alert alert-info">No work was submitted, so only a refund is possible.</div>}
      <div className="stack" role="radiogroup" aria-label="Decision">
        {Object.entries(options).map(([value, o]) => {
          const disabled = o.needsWork && !hasWork
          return (
            <label key={value} className={`role-option ${decision === value ? 'selected' : ''}`} style={disabled ? { opacity: 0.5 } : undefined}>
              <input type="radio" name="decision" value={value} disabled={disabled}
                     checked={decision === value} onChange={() => { setDecision(value); setConfirming(false) }} />
              <strong>{o.title}</strong>
              <span className="muted small">{o.text}</span>
            </label>
          )
        })}
      </div>
      <label className="field" style={{ marginTop: '1rem' }}><span className="field-label">Reasons for your decision (at least 30 characters)</span>
        <textarea rows={4} value={notes} onChange={(e) => setNotes(e.target.value)} />
        <span className="hint">Both sides will read this.</span>
      </label>
      <ErrorNote error={verdict.error} />
      {!confirming ? (
        <button className="btn btn-primary" disabled={!decision || notes.trim().length < 30} onClick={() => setConfirming(true)}>Give verdict</button>
      ) : (
        <div className="alert alert-info">
          Confirm: <strong>{options[decision].title}</strong>. {options[decision].text} This cannot be undone.
          <div className="row">
            <button className="btn btn-primary" disabled={verdict.busy} onClick={() => verdict.run()}>{verdict.busy ? 'Sending…' : 'Yes, give the verdict'}</button>
            <button className="btn btn-ghost" onClick={() => setConfirming(false)}>Back</button>
          </div>
        </div>
      )}
    </div>
  )
}
