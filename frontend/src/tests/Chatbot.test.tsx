// @vitest-environment jsdom

import {
  afterEach,
  beforeEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest'

import {
  cleanup,
  fireEvent,
  render,
  screen,
} from '@testing-library/react'

import '@testing-library/jest-dom/vitest'

import { MemoryRouter } from 'react-router-dom'

import ChatbotPage from '../pages/ChatbotPage'
import CategorySuggestion from '../components/CategorySuggestion'

import {
  chatbotService,
} from '../services/chatbotService'

import type {
  Conversation,
  ChatResponse,
  PredictionResponse,
} from '../types/chatbot'

const sessionId =
  '12345678-1234-4234-8234-123456789012'

const conversation: Conversation = {
  session_id: sessionId,
  citizen_id: 1,
  complaint_id: null,
  intent: 'unknown',
  state: 'active',
  collected_data: {},
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
}

const chatResponse: ChatResponse = {
  session_id: sessionId,
  reply: 'Please provide a complaint title.',
  intent: 'register_complaint',
  state: 'collecting',
  collected_data: {
    category: 'pothole',
  },
  missing_fields: [
    'title',
    'description',
    'address',
  ],
  complaint_id: null,
  reference_id: null,
  requires_confirmation: false,
}

const prediction: PredictionResponse = {
  category: 'streetlight',
  source: 'ml',
  confidence: 0.42,
  requires_confirmation: true,
  model_name: 'logistic_regression',
  model_version: '1.0.0',
  message: 'Suggested streetlight.',
}

function renderChatbot() {
  return render(
    <MemoryRouter>
      <ChatbotPage />
    </MemoryRouter>,
  )
}

async function startChatbot() {
  renderChatbot()

  fireEvent.click(
    screen.getByRole('button', {
      name: 'Start Conversation',
    }),
  )

  await screen.findByText(
    'Welcome to CivicAI!',
  )
}

function sendChatMessage(message: string) {
  fireEvent.change(
    screen.getByLabelText('Chat message'),
    {
      target: { value: message },
    },
  )

  fireEvent.click(
    screen.getByRole('button', {
      name: 'Send message',
    }),
  )
}

beforeEach(() => {
  vi.spyOn(
    chatbotService,
    'startConversation',
  ).mockResolvedValue(conversation)

  vi.spyOn(
    chatbotService,
    'getHistory',
  ).mockResolvedValue({
    session_id: sessionId,
    messages: [
      {
        id: 1,
        role: 'assistant',
        content: 'Welcome to CivicAI!',
        created_at: '2026-01-01T00:00:00Z',
      },
    ],
  })

  vi.spyOn(
    chatbotService,
    'getConversation',
  ).mockResolvedValue(conversation)

  vi.spyOn(
    chatbotService,
    'sendMessage',
  ).mockResolvedValue(chatResponse)

  vi.spyOn(
    chatbotService,
    'predictCategory',
  ).mockResolvedValue(prediction)
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

describe('CivicAI chatbot', () => {
  it('renders the chatbot welcome screen', () => {
    renderChatbot()

    expect(
      screen.getByRole('heading', {
        name: 'AI Assistant',
      }),
    ).toBeInTheDocument()

    expect(
      screen.getByRole('button', {
        name: 'Send message',
      }),
    ).toBeDisabled()
  })

  it('starts a conversation and loads history', async () => {
    await startChatbot()

    expect(
      chatbotService.startConversation,
    ).toHaveBeenCalledTimes(1)

    expect(
      chatbotService.getHistory,
    ).toHaveBeenCalledWith(sessionId)
  })

  it('sends messages and displays assistant replies', async () => {
    await startChatbot()

    sendChatMessage('There is a large pothole.')

    expect(
      await screen.findByText(
        chatResponse.reply,
      ),
    ).toBeInTheDocument()

    expect(
      screen.getByText(
        'There is a large pothole.',
      ),
    ).toBeInTheDocument()

    expect(
      chatbotService.sendMessage,
    ).toHaveBeenCalledWith(
      sessionId,
      'There is a large pothole.',
    )
  })

  it('handles quick registration actions', async () => {
    await startChatbot()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Register a complaint',
      }),
    )

    await screen.findByText(chatResponse.reply)

    expect(
      chatbotService.sendMessage,
    ).toHaveBeenCalledWith(
      sessionId,
      'Register a complaint',
    )
  })

  it('requires confirmation before complaint submission', async () => {
    vi.mocked(
      chatbotService.sendMessage,
    ).mockResolvedValueOnce({
      ...chatResponse,
      state: 'confirming',
      requires_confirmation: true,
      reply: 'Please confirm your complaint.',
    })

    await startChatbot()

    sendChatMessage('Register this complaint')

    const confirmButton =
      await screen.findByRole('button', {
        name: 'Confirm Complaint',
      })

    expect(confirmButton).toBeInTheDocument()

    expect(
      chatbotService.sendMessage,
    ).toHaveBeenCalledTimes(1)

    vi.mocked(
      chatbotService.sendMessage,
    ).mockResolvedValueOnce({
      ...chatResponse,
      state: 'completed',
      complaint_id: 1,
      reference_id: 'CIV-2026-ABCDEF123456',
      reply: 'Complaint registered successfully.',
    })

    fireEvent.click(confirmButton)

    expect(
      await screen.findByText(
        'Complaint registered successfully.',
      ),
    ).toBeInTheDocument()

    expect(
      chatbotService.sendMessage,
    ).toHaveBeenLastCalledWith(
      sessionId,
      'yes',
    )

    expect(
      screen.getByRole('link', {
        name: 'View Complaint',
      }),
    ).toHaveAttribute(
      'href',
      '/complaints/1',
    )

    expect(
      screen.getByLabelText('Chat message'),
    ).toBeDisabled()
  })

  it('handles cancelled conversations', async () => {
    vi.mocked(
      chatbotService.sendMessage,
    ).mockResolvedValueOnce({
      ...chatResponse,
      state: 'cancelled',
      reply: 'Your conversation was cancelled.',
    })

    await startChatbot()

    sendChatMessage('cancel')

    expect(
      await screen.findByText(
        'Conversation cancelled',
      ),
    ).toBeInTheDocument()

    expect(
      screen.getByLabelText('Chat message'),
    ).toBeDisabled()
  })

  it('synchronizes history after a message failure', async () => {
    vi.mocked(
      chatbotService.sendMessage,
    ).mockRejectedValueOnce(
      new Error('Network error'),
    )

    await startChatbot()

    sendChatMessage('Register a complaint')

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent('Network error')

    expect(
      screen.getByLabelText('Chat message'),
    ).toBeDisabled()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Refresh Conversation',
      }),
    )

    await screen.findByRole('button', {
      name: 'Register a complaint',
    })

    expect(
      chatbotService.getConversation,
    ).toHaveBeenCalledWith(sessionId)

    expect(
      chatbotService.sendMessage,
    ).toHaveBeenCalledTimes(1)
  })

  it('handles conversation creation failure', async () => {
    vi.mocked(
      chatbotService.startConversation,
    ).mockRejectedValueOnce(
      new Error('Unable to start conversation.'),
    )

    renderChatbot()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Start Conversation',
      }),
    )

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent(
      'Unable to start conversation.',
    )
  })
})

describe('ML category suggestions', () => {
  const description =
    'The entire lane is dark after sunset.'

  it('disables prediction for insufficient text', () => {
    render(
      <CategorySuggestion
        description=""
        onAccept={vi.fn()}
      />,
    )

    expect(
      screen.getByRole('button', {
        name: 'Suggest Category',
      }),
    ).toBeDisabled()
  })

  it('requires explicit acceptance of suggestions', async () => {
    const onAccept = vi.fn()

    render(
      <CategorySuggestion
        description={description}
        onAccept={onAccept}
      />,
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Suggest Category',
      }),
    )

    expect(
      await screen.findByText('Streetlights'),
    ).toBeInTheDocument()

    expect(
      onAccept,
    ).not.toHaveBeenCalled()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Use Suggested Category',
      }),
    )

    expect(
      onAccept,
    ).toHaveBeenCalledWith('streetlight')
  })

  it('requests manual selection when prediction is unavailable', async () => {
    vi.mocked(
      chatbotService.predictCategory,
    ).mockResolvedValueOnce({
      ...prediction,
      category: null,
      source: 'clarification',
      confidence: null,
    })

    render(
      <CategorySuggestion
        description={description}
        onAccept={vi.fn()}
      />,
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Suggest Category',
      }),
    )

    expect(
      await screen.findByText(
        /unable to determine a reliable category/i,
      ),
    ).toBeInTheDocument()
  })

  it('hides stale suggestions when the description changes', async () => {
    const onAccept = vi.fn()

    const { rerender } = render(
      <CategorySuggestion
        description={description}
        onAccept={onAccept}
      />,
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Suggest Category',
      }),
    )

    await screen.findByText('Streetlights')

    rerender(
      <CategorySuggestion
        description="Large pothole near the junction."
        onAccept={onAccept}
      />,
    )

    expect(
      screen.queryByRole('button', {
        name: 'Use Suggested Category',
      }),
    ).not.toBeInTheDocument()

    expect(onAccept).not.toHaveBeenCalled()
  })
})