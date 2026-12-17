import DashboardShell from '../../components/DashboardShell'
import StatCard from '../../components/StatCard'

const money = (n) => `$${Number(n).toFixed(2)}`

export default function ClientDashboard() {
  return (
    <DashboardShell path="/dashboard/client" subtitle="Plan projects, hire Freelancers and approve their work step by step.">
      {(d) => (
        <div className="grid">
          <StatCard label="Your projects" value={d.projects} />
          <StatCard label="Wallet balance" value={money(d.walletBalance)} hint="Available to lock for steps" />
          <StatCard label="Locked balance" value={money(d.lockedBalance)} hint="Held safely for active steps" />
        </div>
      )}
    </DashboardShell>
  )
}
