import type { ComplaintCategory } from './complaint'

export type ConversationIntent =
  | 'unknown'
  | 'register_complaint'
  | 'track_complaint'
  | 'help'

export type ConversationState =
  | 'active'
  | 'collecting'
  | 'confirming'
  | 'completed'
  | 'cancelled'

export interface CollectedComplaintData {
  category?: ComplaintCategory | null
  title?: string | null
  description?: string | null
  address?: string | null
}

export interface Conversation {
  session_id: string
  citizen_id: number
  complaint_id: number | null
  intent: ConversationIntent
  state: ConversationState
  collected_data: CollectedComplaintData
  created_at: string
  updated_at: string
}

export interface ConversationMessage {
  id: number
  role: 'user' | 'assistant'
  content: string
  created_at: string
}

export interface ConversationHistory {
  session_id: string
  messages: ConversationMessage[]
}

export interface ChatResponse {
  session_id: string
  reply: string
  intent: ConversationIntent
  state: ConversationState
  collected_data: CollectedComplaintData
  missing_fields: string[]
  complaint_id: number | null
  reference_id: string | null
  requires_confirmation: boolean
}

export interface PredictionResponse {
  category: ComplaintCategory | null
  source: 'rule' | 'ml' | 'clarification'
  confidence: number | null
  requires_confirmation: boolean
  model_name: string | null
  model_version: string | null
  message: string
}