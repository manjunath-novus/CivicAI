import {
  ArrowRight,
  CalendarDays,
  ClipboardList,
} from 'lucide-react'

import { Link } from 'react-router-dom'

import ComplaintStatus from './ComplaintStatus'

import {
  CATEGORY_LABELS,
} from '../types/complaint'

import type {
  ComplaintSummary,
} from '../types/complaint'

interface Props {
  complaint: ComplaintSummary
}

export default function ComplaintCard({
  complaint,
}: Props) {
  return (
    <article className="complaint-card">
      <div className="complaint-card-top">
        <div className="complaint-icon">
          <ClipboardList size={22} />
        </div>

        <ComplaintStatus status={complaint.status} />
      </div>

      <p className="complaint-reference">
        {complaint.reference_id}
      </p>

      <h3>{complaint.title}</h3>

      <p className="muted-text">
        {CATEGORY_LABELS[complaint.category]}
      </p>

      <div className="complaint-meta">
        <span>
          <CalendarDays size={15} />
          {new Date(
            complaint.created_at,
          ).toLocaleDateString('en-IN')}
        </span>

        <span
          className={`priority-text priority-${complaint.priority}`}
        >
          {complaint.priority} priority
        </span>
      </div>

      <Link
        className="complaint-details-link"
        to={`/complaints/${complaint.id}`}
        aria-label={`View details for ${complaint.reference_id}`}
      >
        View Details
        <ArrowRight size={16} />
      </Link>
    </article>
  )
}