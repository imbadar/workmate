import { useState } from 'react'
import { api } from '../api/client'
import { useAction } from '../api/useAction'
import { useAuth } from '../context/AuthContext'
import ErrorNote from './ErrorNote'
import { money } from '../utils/format'

// Adds simulated money to the Client's wallet (the money is tied to one project in the ledger)
export default function DepositForm({ projectId, defaultAmount = '', onDone }) {
  const { refreshUser } = useAuth()
  const [amount, setAmount] = useState(String(defaultAmount))
  const [added, setAdded] = useState(null)
  const deposit = useAction(async () => {
    await api.post(`/projects/${projectId}/deposit`, { amount: Number(amount) })
    setAdded(Number(amount))
    await refreshUser()
    onDone?.()
  })

  return (
    <div>
      <div className="row">
        <input aria-label="Deposit amount ($)" type="number" min="1" step="0.01" style={{ maxWidth: 160 }}
               value={amount} onChange={(e) => { setAmount(e.target.value); setAdded(null) }} />
        <button className="btn btn-primary" disabled={deposit.busy || !(Number(amount) > 0)} onClick={() => deposit.run()}>
          {deposit.busy ? 'Adding…' : 'Add funds'}
        </button>
        {added !== null && <span className="chip">Added {money(added)}</span>}
      </div>
      <p className="hint">Simulated money for this project. No real payment is made.</p>
      <ErrorNote error={deposit.error} />
    </div>
  )
}
