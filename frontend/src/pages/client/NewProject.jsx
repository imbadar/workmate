import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../../api/client'
import { useAction } from '../../api/useAction'
import Field from '../../components/Field'
import ErrorNote from '../../components/ErrorNote'
import { money, toCents } from '../../utils/format'

const inDays = (days) => new Date(Date.now() + days * 86400000).toISOString().slice(0, 10)

// The server sends ISO dates; the date input wants yyyy-mm-dd
const toStep = (m) => ({ title: m.title, criteria: m.deliverableCriteria, amount: String(m.amount), date: m.dueDate.slice(0, 10) })

export default function NewProject() {
  const navigate = useNavigate()
  const [form, setForm] = useState({ title: '', rawDescription: '', totalBudget: '' })
  const [plan, setPlan] = useState(null) // null = step 1 (describe), object = step 2 (review and edit)
  const [problem, setProblem] = useState('')

  const budget = Number(form.totalBudget)
  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value })

  const generate = useAction(async () => {
    const json = await api.post('/projects/ai-plan', {
      title: form.title.trim(), rawDescription: form.rawDescription.trim(), totalBudget: budget })
    const d = json.data
    setPlan({ summary: d.aiSummary, skills: d.requiredSkills.join(', '), source: d.source, steps: d.milestones.map(toStep) })
  })

  const publish = useAction(async () => {
    const body = {
      title: form.title.trim(), rawDescription: form.rawDescription.trim(), aiSummary: plan.summary,
      requiredSkills: plan.skills.split(',').map((s) => s.trim()).filter(Boolean), totalBudget: budget,
      milestones: plan.steps.map((s, i) => ({
        stepOrder: i + 1, title: s.title, deliverableCriteria: s.criteria, amount: Number(s.amount),
        dueDate: new Date(`${s.date}T23:59:00`).toISOString() })),
    }
    const json = await api.post('/projects', body)
    navigate(`/client/projects/${json.data.id}`)
  })

  function startPlanning(e) {
    e.preventDefault()
    if (!(budget >= 10)) return setProblem('The budget must be at least $10.')
    setProblem('')
    generate.run()
  }

  function writeStepsMyself() {
    if (form.title.trim().length < 5 || !(budget >= 10)) return setProblem('Add a title (5+ characters) and a budget of at least $10 first.')
    setProblem('')
    const each = Math.floor((toCents(budget) / 3)) / 100
    const amounts = [each, each, Math.round((budget - each * 2) * 100) / 100]
    setPlan({ summary: '', skills: '', source: 'manual', steps: amounts.map((a, i) => (
      { title: '', criteria: '', amount: String(a), date: inDays(7 * (i + 1)) })) })
  }

  const setStep = (i, field, value) => setPlan({ ...plan, steps: plan.steps.map((s, j) => (j === i ? { ...s, [field]: value } : s)) })
  const stepsTotal = plan ? plan.steps.reduce((sum, s) => sum + toCents(s.amount), 0) : 0
  const balanced = plan && stepsTotal === toCents(budget)
  const complete = plan && plan.skills.trim() && plan.steps.every((s) => s.title.trim() && s.criteria.trim() && s.date && Number(s.amount) >= 1)

  function fixLastStep() {
    const others = plan.steps.slice(0, -1).reduce((sum, s) => sum + toCents(s.amount), 0)
    setStep(plan.steps.length - 1, 'amount', String((toCents(budget) - others) / 100))
  }

  if (!plan) {
    return (
      <form className="card narrow" onSubmit={startPlanning}>
        <h1>New project</h1>
        <p className="muted">Describe what you need in plain English. The planner splits it into 3–4 paid steps for you to review.</p>
        <Field label="Project title" hint="At least 5 characters">
          <input name="title" value={form.title} onChange={change} minLength={5} required />
        </Field>
        <Field label="Describe your project" hint="What should be built, for whom, and any must-have features">
          <textarea name="rawDescription" rows={6} value={form.rawDescription} onChange={change} minLength={20} required />
        </Field>
        <Field label="Total budget ($)">
          <input name="totalBudget" type="number" min="10" step="0.01" value={form.totalBudget} onChange={change} required />
        </Field>
        {problem && <div className="alert alert-error" role="alert">{problem}</div>}
        <ErrorNote error={generate.error} />
        <div className="row">
          <button className="btn btn-primary" disabled={generate.busy}>{generate.busy ? 'Planning…' : 'Generate plan with AI'}</button>
          <button type="button" className="btn btn-ghost" onClick={writeStepsMyself}>Write the steps myself</button>
        </div>
      </form>
    )
  }

  return (
    <div className="stack">
      <div className="page-head">
        <div>
          <h1>{form.title}</h1>
          <p className="muted">
            {plan.source === 'llm' && 'Plan written by the AI model. '}
            {plan.source === 'fallback' && 'Plan written by the built-in planner. '}
            Review everything, change what you like, then publish. Budget: <strong>{money(budget)}</strong>
          </p>
        </div>
        <button className="btn btn-ghost" onClick={() => setPlan(null)}>Start over</button>
      </div>

      <div className="card">
        <Field label="Summary"><textarea rows={3} value={plan.summary} onChange={(e) => setPlan({ ...plan, summary: e.target.value })} /></Field>
        <Field label="Required skills" hint="Separate with commas">
          <input value={plan.skills} onChange={(e) => setPlan({ ...plan, skills: e.target.value })} />
        </Field>
      </div>

      {plan.steps.map((s, i) => (
        <div className="card" key={i}>
          <div className="page-head">
            <h2>Step {i + 1}</h2>
            {plan.steps.length > 3 && (
              <button className="btn btn-ghost" onClick={() => setPlan({ ...plan, steps: plan.steps.filter((_, j) => j !== i) })}>Remove</button>
            )}
          </div>
          <Field label={`Step ${i + 1} title`}><input value={s.title} onChange={(e) => setStep(i, 'title', e.target.value)} /></Field>
          <Field label={`Step ${i + 1} acceptance criteria`} hint="How will you decide the work is done?">
            <textarea rows={2} value={s.criteria} onChange={(e) => setStep(i, 'criteria', e.target.value)} />
          </Field>
          <div className="two-cols">
            <Field label={`Step ${i + 1} amount ($)`}>
              <input type="number" min="1" step="0.01" value={s.amount} onChange={(e) => setStep(i, 'amount', e.target.value)} />
            </Field>
            <Field label={`Step ${i + 1} due date`}>
              <input type="date" value={s.date} onChange={(e) => setStep(i, 'date', e.target.value)} />
            </Field>
          </div>
        </div>
      ))}

      {plan.steps.length < 4 && (
        <button className="btn btn-ghost" onClick={() => setPlan({ ...plan, steps: [...plan.steps, { title: '', criteria: '', amount: '1', date: inDays(35) }] })}>
          Add a step
        </button>
      )}

      <div className={`card total ${balanced ? 'ok' : 'bad'}`}>
        <span>Steps add up to <strong>{money(stepsTotal / 100)}</strong> of <strong>{money(budget)}</strong></span>
        {!balanced && <button className="btn btn-ghost" onClick={fixLastStep}>Adjust the last step to match</button>}
      </div>
      <ErrorNote error={publish.error} />
      <div>
        <button className="btn btn-primary" disabled={!balanced || !complete || publish.busy} onClick={() => publish.run()}>
          {publish.busy ? 'Publishing…' : 'Publish project'}
        </button>
      </div>
    </div>
  )
}
