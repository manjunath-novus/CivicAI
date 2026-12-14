import { apiRequest } from './api'

import type {
  Conversation,
  ConversationHistory,
  ChatResponse,
  PredictionResponse,
} from '../types/chatbot'

const BASE_PATH = '/chatbot/conversations'

export const chatbotService = {
  startConversation(): Promise<Conversation> {
    return apiRequest<Conversation>(BASE_PATH, {
      method: 'POST',
      body: JSON.stringify({}),
    })
  },

  getConversation(
    sessionId: string,
  ): Promise<Conversation> {
    return apiRequest<Conversation>(
      `${BASE_PATH}/${encodeURIComponent(sessionId)}`,
    )
  },

  getHistory(
    sessionId: string,
  ): Promise<ConversationHistory> {
    return apiRequest<ConversationHistory>(
      `${BASE_PATH}/${encodeURIComponent(sessionId)}/messages`,
    )
  },

  sendMessage(
    sessionId: string,
    message: string,
  ): Promise<ChatResponse> {
    return apiRequest<ChatResponse>(
      `${BASE_PATH}/${encodeURIComponent(sessionId)}/messages`,
      {
        method: 'POST',
        body: JSON.stringify({
          message: message.trim(),
        }),
      },
    )
  },

  predictCategory(
    text: string,
    signal?: AbortSignal,
  ): Promise<PredictionResponse> {
    return apiRequest<PredictionResponse>(
      '/predictions/category',
      {
        method: 'POST',
        body: JSON.stringify({ text: text.trim() }),
        signal,
      },
    )
  },
}