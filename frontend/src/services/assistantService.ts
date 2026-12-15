import { apiRequest } from './api'

import {
  validateAssistantQuestion,
} from '../types/assistant'

import type {
  AssistantAskRequest,
  AssistantAskResponse,
} from '../types/assistant'

export const assistantService = {
  async ask(
    question: string,
    signal?: AbortSignal,
  ): Promise<AssistantAskResponse> {
    const trimmed = question.trim()

    const validationError =
      validateAssistantQuestion(trimmed)

    if (validationError) {
      throw new Error(validationError)
    }

    const payload: AssistantAskRequest = {
      question: trimmed,
    }

    return apiRequest<AssistantAskResponse>(
      '/assistant/ask',
      {
        method: 'POST',
        body: JSON.stringify(payload),
        signal,
      },
    )
  },
}