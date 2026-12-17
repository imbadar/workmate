import { useState } from 'react'
import { useFetch } from '../../api/useFetch'
import { useAuth } from '../../context/AuthContext'
import DepositForm from '../../components/DepositForm'
import ErrorNote from '../../components/ErrorNote'
import Pagination from '../../components/Pagination'
import Spinner from '../../components/Spinner'
import StatCard from '../../components/StatCard'
import { dateTime, money } from '../../utils/format'

const LIMIT = 10
const TYPES = {
  deposit: 'Deposit',
  step_lock: 'Locked for a step',
  step_release: 'Step payment',
  platform_fee: 'Platform fee (8%)',
  dispute_refund: 'Refund after dispute',
}

// Deposits are made for one of the Client's projects, so the Client picks which one
function AddFunds({ onDone }) {
  const [projectId, setProjectId] = useState('')
  const { data } = useFetch('/projects/mine', { limit: 50 })
  const open = (data?.data ?? []).filter((p) => ['open', 'in_progress'].includes(p.status))
  const chosen = projectId || open[0]?.id
  return (
    <div className="card" style={{ marginTop: '1rem' }}>
      <h2>Add funds</h2>
      {open.length === 0 ? <p className="muted">Create a project first. Deposits are made for one of your projects.</p> : (
        <>
          <label className="field"><span className="field-label">For project</span>
            <select value={chosen} onChange={(e) => setProjectId(e.target.value)} style={{ maxWidth: 360 }}>
              {open.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}
            </select>
          </label>
          <DepositForm key={chosen} projectId={chosen} onDone={onDone} />
        </>
      )}
    </div>
  )
}

export default function Wallet() {
  const { user } = useAuth()
  const [page, setPage] = useState(1)
  const wallet = useFetch('/wallet')
  const ledger = useFetch('/wallet/transactions', { page, limit: LIMIT })
  const w = wallet.data?.data

  return (
    <>
      <h1>Wallet</h1>
      <p className="muted">All money in WorkMate is simulated for this project.</p>
      {wallet.loading && !w && <Spinner />}
      <ErrorNote error={wallet.error} />
      {w && (
        <div className="grid">
          <StatCard label="Available" value={money(w.walletBalance)} hint="You can spend or lock this" />
          {user.role === 'client' && <StatCard label="Locked for steps" value={money(w.lockedBalance)} hint="Released only on approval" />}
          {user.role === 'freelancer' && <StatCard label="Pending" value={money(w.pendingAmount)} hint="Locked for your active steps" />}
        </div>
      )}

      {user.role === 'client' && <AddFunds onDone={() => { wallet.reload(); ledger.reload() }} />}

      <h2 style={{ marginTop: '1.5rem' }}>Transactions</h2>
      <ErrorNote error={ledger.error} />
      {ledger.data && ledger.data.data.length === 0 && <div className="card muted">No transactions yet.</div>}
      {ledger.data && ledger.data.data.length > 0 && (
        <div className="card table-wrap">
          <table>
            <thead><tr><th>Date</th><th>What</th><th>Direction</th><th>Amount</th><th>Fee</th><th>Net</th></tr></thead>
            <tbody>
              {ledger.data.data.map((t) => {
                const incoming = t.toUserId === user.id
                const direction = incoming ? 'In' : t.type === 'step_lock' ? 'Locked' : 'Out'
                return (
                  <tr key={t.id}>
                    <td>{dateTime(t.createdAt)}</td><td>{TYPES[t.type]}</td>
                    <td><span className={`status ${incoming ? 'status-approved' : direction === 'Locked' ? 'status-submitted' : ''}`}>{direction}</span></td>
                    <td>{money(t.grossAmount)}</td><td>{money(t.platformFee)}</td><td>{money(t.netAmount)}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
          <Pagination page={ledger.data.page} limit={ledger.data.limit} total={ledger.data.total} onChange={setPage} />
        </div>
      )}
    </>
  )
}
