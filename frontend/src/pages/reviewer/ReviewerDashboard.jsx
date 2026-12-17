import { Link } from 'react-router-dom'
import DashboardShell from '../../components/DashboardShell'
import StatCard from '../../components/StatCard'

export default function ReviewerDashboard() {
  return (
    <DashboardShell path="/dashboard/reviewer" subtitle="Review disputes fairly and issue binding verdicts.">
      {(d) => (
        <>
          <div className="grid">
            <StatCard label="Assigned to you" value={d.assigned} hint="Open or under review" />
            <StatCard label="Waiting for a Reviewer" value={d.unassigned} hint="Anyone can take these" />
          </div>
          <p style={{ marginTop: '1.25rem' }}><Link className="btn btn-primary" to="/reviewer/disputes">Open the case queue</Link></p>
        </>
      )}
    </DashboardShell>
  )
}
