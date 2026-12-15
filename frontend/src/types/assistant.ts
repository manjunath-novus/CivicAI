export type AssistantMode =
  | 'generated'
  | 'retrieval_only'
  | 'insufficient_context'

export type AssistantReason =
  | 'llm_disabled'
  | 'provider_unavailable'
  | 'invalid_generation'
  | 'no_relevant_context'
  | 'model_abstained'

export interface KnowledgeSource {
  chunk_id: string
  source: string
  title: string
  section: string
  text: string
  score: number
}

export interface AssistantAskRequest {
  question: string
}

export interface AssistantAskResponse {
  question: string
  answer: string
  mode: AssistantMode
  reason: AssistantReason | null
  model_name: string | null
  sources: KnowledgeSource[]
  disclaimer: string
}

export interface AssistantExchange {
  id: number
  question: string
  response: AssistantAskResponse
}

export const MIN_QUESTION_LENGTH = 3

export const MAX_QUESTION_LENGTH = 1000

export const MAX_LOCAL_EXCHANGES = 30

export const ASSISTANT_MODE_LABELS:
  Record<AssistantMode, string> = {
    generated: 'AI-generated answer',
    retrieval_only: 'Knowledge-base answer',
    insufficient_context: 'Insufficient context',
  }

export const ASSISTANT_REASON_MESSAGES:
  Record<AssistantReason, string> = {
    llm_disabled:
      'AI generation is disabled. Relevant knowledge passages are shown instead.',

    provider_unavailable:
      'The AI provider is temporarily unavailable. Relevant knowledge passages are shown instead.',

    invalid_generation:
      'The generated response did not pass validation. Relevant knowledge passages are shown instead.',

    no_relevant_context:
      'No sufficiently relevant knowledge passages were found.',

    model_abstained:
      'The language model could not answer using the available knowledge sources.',
  }

export const SUGGESTED_QUESTIONS = [
  'How do I register a municipal complaint?',
  'How do I report a pothole?',
  'How can I track my complaint status?',
  'How do I report a broken streetlight?',
  'What images can I upload as evidence?',
  'Can I reopen a resolved complaint?',
] as const

export function validateAssistantQuestion(
  question: string,
): string | null {
  const trimmed = question.trim()

  if (trimmed.length < MIN_QUESTION_LENGTH) {
    return 'Enter a question with at least 3 characters.'
  }

  if (trimmed.length > MAX_QUESTION_LENGTH) {
    return 'Question must not exceed 1000 characters.'
  }

  return null
}