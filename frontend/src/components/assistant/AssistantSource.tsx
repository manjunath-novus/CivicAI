import { BookOpen, FileText } from 'lucide-react'

import type {
  KnowledgeSource,
} from '../../types/assistant'

interface AssistantSourceProps {
  source: KnowledgeSource
  position: number
}

export default function AssistantSource({
  source,
  position,
}: AssistantSourceProps) {
  return (
    <details className="assistant-source">
      <summary className="assistant-source-summary">
        <BookOpen size={18} />

        <div className="assistant-source-heading">
          <strong>
            Source {position}: {source.title}
          </strong>

          <small>{source.section}</small>
        </div>
      </summary>

      <div className="assistant-source-body">
        <p>{source.text}</p>

        <div className="assistant-source-meta">
          <FileText size={15} />

          <span>{source.source}</span>
        </div>

        <small>
          Retrieval similarity:{' '}
          {source.score.toFixed(3)}
        </small>

        <small className="assistant-score-note">
          Similarity measures relevance, not
          the probability that an answer is correct.
        </small>
      </div>
    </details>
  )
}