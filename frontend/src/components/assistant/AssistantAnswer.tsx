import {
  Bot,
  BookOpen,
  CircleHelp,
} from 'lucide-react'

import AssistantSource from './AssistantSource'

import {
  ASSISTANT_MODE_LABELS,
  ASSISTANT_REASON_MESSAGES,
} from '../../types/assistant'

import type {
  AssistantAskResponse,
} from '../../types/assistant'

interface AssistantAnswerProps {
  response: AssistantAskResponse
}

export default function AssistantAnswer({
  response,
}: AssistantAnswerProps) {
  const ModeIcon =
    response.mode === 'generated'
      ? Bot
      : response.mode === 'retrieval_only'
        ? BookOpen
        : CircleHelp

  return (
    <article
      className={
        `assistant-answer assistant-${response.mode}`
      }
      aria-label="Assistant response"
    >
      <div className="assistant-answer-heading">
        <div className="assistant-answer-icon">
          <ModeIcon size={20} />
        </div>

        <div>
          <strong>
            {ASSISTANT_MODE_LABELS[response.mode]}
          </strong>

          {response.mode === 'generated' &&
            response.model_name && (
              <small>
                Model: {response.model_name}
              </small>
            )}
        </div>
      </div>

      {response.reason && (
        <p className="assistant-mode-notice">
          {ASSISTANT_REASON_MESSAGES[response.reason]}
        </p>
      )}

      <div className="assistant-answer-text">
        {response.answer}
      </div>

      {response.sources.length > 0 && (
        <section
          className="assistant-sources"
          aria-label="Knowledge sources"
        >
          <h3>
            <BookOpen size={17} />

            Knowledge sources
            {' '}
            ({response.sources.length})
          </h3>

          {response.sources.map(
            (source, index) => (
              <AssistantSource
                key={source.chunk_id}
                source={source}
                position={index + 1}
              />
            ),
          )}
        </section>
      )}

      <p className="assistant-disclaimer">
        {response.disclaimer}
      </p>
    </article>
  )
}