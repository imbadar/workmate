import DashboardShell from '../../components/DashboardShell'
import StatCard from '../../components/StatCard'

export default function FreelancerDashboard() {
  return (
    <DashboardShell path="/dashboard/freelancer" subtitle="Find projects, deliver step by step and build your reliability.">
      {(d) => (
        <div className="grid">
          <StatCard label="Proposals sent" value={d.proposals} />
          <StatCard label="Wallet balance" value={`$${Number(d.walletBalance).toFixed(2)}`} />
          <StatCard label="Steps completed" value={d.completedCount} />
          <StatCard label="On-time rate" value={`${Number(d.onTimeRate).toFixed(0)}%`} />
        </div>
      )}
    </DashboardShell>
  )
}
