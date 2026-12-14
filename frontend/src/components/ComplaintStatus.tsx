import { STATUS_LABELS } from '../types/complaint'

import type {
  ComplaintStatus as Status,
} from '../types/complaint'

interface Props {
  status: Status
}

export default function ComplaintStatus({
  status,
}: Props) {
  return (
    <span className={`status-badge status-${status}`}>
      <span className="status-dot" />
      {STATUS_LABELS[status]}
    </span>
  )
}