import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../../api/client'
import { useAction } from '../../api/useAction'
import { useFetch } from '../../api/useFetch'
import { useAuth } from '../../context/AuthContext'
import ErrorNote from '../../components/ErrorNote'
import Spinner from '../../components/Spinner'
import StatusBadge from '../../components/StatusBadge'
import { money, shortDate } from '../../utils/format'
import { skillOverlap } from '../../utils/match'

function ApplyForm({ project, onApplied }) {
  const [form, setForm] = useState({ coverLetter: '', bidAmount: String(project.totalBudget), estimatedDays: '14' })
  const [pitchSource, setPitchSource] = useState('')
  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value })

  const draft = useAction(async () => {
    const json = await api.post(`/projects/${project.id}/proposals/draft-pitch`)
    setForm((f) => ({ ...f, coverLetter: json.data.coverLetter }))
    setPitchSource(json.data.source)
  })
  const apply = useAction(async () => {
    await api.post(`/projects/${project.id}/proposals`, {
      coverLetter: form.coverLetter.trim(), bidAmount: Number(form.bidAmount), estimatedDays: Number(form.estimatedDays) })
    onApplied()
  })

  return (
    <div className="card">
      <h2>Send a proposal</h2>
      <div className="row">
        <button className="btn btn-ghost" disabled={draft.busy} onClick={() => draft.run()}>{draft.busy ? 'Writing…' : 'Draft a cover letter with AI'}</button>
        {pitchSource && <span className="muted small">Draft by {pitchSource === 'llm' ? 'the AI model' : 'the built-in writer'}. Edit it before sending.</span>}
      </div>
      <ErrorNote error={draft.error} />
      <label className="field" style={{ marginTop: '.75rem' }}><span className="field-label">Cover letter</span>
        <textarea name="coverLetter" rows={7} value={form.coverLetter} onChange={change} />
      </label>
      <div className="two-cols">
        <label className="field"><span className="field-label">Your bid ($)</span>
          <input name="bidAmount" type="number" min="10" step="0.01" value={form.bidAmount} onChange={change} />
          <span className="hint">The Client's budget is {money(project.totalBudget)}. Bids far above it lower your match score.</span>
        </label>
        <label className="field"><span className="field-label">Days needed</span>
          <input name="estimatedDays" type="number" min="1" step="1" value={form.estimatedDays} onChange={change} />
        </label>
      </div>
      <ErrorNote error={apply.error} />
      <button className="btn btn-primary" disabled={apply.busy || !form.coverLetter.trim()} onClick={() => apply.run()}>
        {apply.busy ? 'Sending…' : 'Send proposal'}
      </button>
    </div>
  )
}

export default function ProjectView() {
  const { projectId } = useParams()
  const { user } = useAuth()
  const project = useFetch(`/projects/${projectId}`)
  const mine = useFetch('/proposals/mine', { limit: 50 })

  if (project.loading && !project.data) return <Spinner />
  if (project.error) return <><Link to="/freelancer/browse">← Find work</Link><ErrorNote error={project.error} /></>
  const p = project.data.data
  const existing = mine.data?.data.find((x) => x.projectId === p.id)
  const { matched, total } = skillOverlap(p.requiredSkills, user.skills)

  return (
    <div className="stack">
      <Link to="/freelancer/browse">← Find work</Link>
      <div className="card">
        <div className="page-head">
          <div><h1>{p.title}</h1><p className="muted small">Posted {shortDate(p.createdAt)}</p></div>
          <div className="list-meta"><strong>{money(p.totalBudget)}</strong><StatusBadge status={p.status} /></div>
        </div>
        {p.aiSummary && <p>{p.aiSummary}</p>}
        <h2>What the Client wrote</h2>
        <p className="pre">{p.rawDescription}</p>
        <div className="chips">{p.requiredSkills.map((s) => <span key={s} className={`tag ${matched.includes(s) ? 'tag-match' : ''}`}>{s}</span>)}</div>
        <p className="muted small">You have {matched.length} of {total} required skills.</p>
      </div>

      <div className="card">
        <h2>Steps and payment</h2>
        <p className="muted small">You are paid step by step. Each step's money is locked before you start it.</p>
        <div className="table-wrap"><table>
          <thead><tr><th>#</th><th>Step</th><th>Amount</th><th>Due</th></tr></thead>
          <tbody>{p.milestones.map((m) => (
            <tr key={m.id}><td>{m.stepOrder}</td><td><strong>{m.title}</strong><div className="muted small">{m.deliverableCriteria}</div></td>
              <td>{money(m.amount)}</td><td>{shortDate(m.dueDate)}</td></tr>
          ))}</tbody>
        </table></div>
      </div>

      {existing ? (
        <div className="card">
          <div className="page-head"><h2>Your proposal</h2><StatusBadge status={existing.status} /></div>
          <p>Match score <strong>{existing.aiMatchScore}/100</strong> · bid {money(existing.bidAmount)} · {existing.estimatedDays} days</p>
          <div className="score"><div className="score-bar" style={{ width: `${existing.aiMatchScore}%` }} /></div>
          <p className="pre small">{existing.coverLetter}</p>
          {existing.status === 'accepted' && <Link className="btn btn-primary" to={`/freelancer/work/${p.id}`}>Go to your work</Link>}
        </div>
      ) : p.status === 'open' ? (
        <ApplyForm project={p} onApplied={mine.reload} />
      ) : (
        <div className="alert alert-info">This project is no longer open for proposals.</div>
      )}
    </div>
  )
}
