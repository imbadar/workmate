import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useFetch } from '../../api/useFetch'
import { useAuth } from '../../context/AuthContext'
import ErrorNote from '../../components/ErrorNote'
import Pagination from '../../components/Pagination'
import Spinner from '../../components/Spinner'
import { money, shortDate } from '../../utils/format'
import { skillOverlap } from '../../utils/match'

export default function BrowseProjects() {
  const { user } = useAuth()
  const [form, setForm] = useState({ skill: '', minBudget: '', maxBudget: '' })
  const [filters, setFilters] = useState(form) // applied only when "Search" is pressed
  const [page, setPage] = useState(1)
  const { data, loading, error } = useFetch('/projects', { ...filters, page, limit: 10 })
  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value })

  return (
    <>
      <h1>Find work</h1>
      <p className="muted">Open projects from Clients. Skills you already have are highlighted.</p>
      <form className="card filters" onSubmit={(e) => { e.preventDefault(); setPage(1); setFilters(form) }}>
        <input aria-label="Skill" name="skill" placeholder="Skill, e.g. React" value={form.skill} onChange={change} />
        <input aria-label="Minimum budget" name="minBudget" type="number" min="0" placeholder="Min budget" value={form.minBudget} onChange={change} />
        <input aria-label="Maximum budget" name="maxBudget" type="number" min="0" placeholder="Max budget" value={form.maxBudget} onChange={change} />
        <button className="btn btn-primary">Search</button>
      </form>
      {loading && !data && <Spinner />}
      <ErrorNote error={error} />
      {data?.data.length === 0 && <div className="card muted" style={{ marginTop: '1rem' }}>No open projects match. Try fewer filters.</div>}
      <div className="list" style={{ marginTop: '1rem' }}>
        {data?.data.map((p) => {
          const { matched, total } = skillOverlap(p.requiredSkills, user.skills)
          return (
            <Link key={p.id} to={`/freelancer/browse/${p.id}`} className="card list-item">
              <div>
                <strong>{p.title}</strong>
                <div className="chips">
                  {p.requiredSkills.map((s) => <span key={s} className={`tag ${matched.includes(s) ? 'tag-match' : ''}`}>{s}</span>)}
                </div>
                <div className="muted small">You have {matched.length} of {total} skills · posted {shortDate(p.createdAt)}</div>
              </div>
              <strong>{money(p.totalBudget)}</strong>
            </Link>
          )
        })}
        {data && <Pagination page={data.page} limit={data.limit} total={data.total} onChange={setPage} />}
      </div>
    </>
  )
}
