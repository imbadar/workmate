export default function StatCard({ label, value, hint }) {
  return (
    <div className="card stat">
      <span className="muted small">{label}</span>
      <strong className="stat-value">{value}</strong>
      {hint && <span className="muted small">{hint}</span>}
    </div>
  )
}
