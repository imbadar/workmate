import { label } from '../utils/format'

export default function StatusBadge({ status }) {
  return <span className={`status status-${status}`}>{label(status)}</span>
}
