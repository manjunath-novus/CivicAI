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
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react'

import '@testing-library/jest-dom/vitest'

import {
  MemoryRouter,
} from 'react-router-dom'

import AssistantPage from '../pages/AssistantPage'

import {
  assistantService,
} from '../services/assistantService'

import type {
  AssistantAskResponse,
} from '../types/assistant'

vi.mock('../services/assistantService', () => ({
  assistantService: {
    ask: vi.fn(),
  },
}))

const QUESTION =
  'How do I report a pothole?'

const generatedResponse: AssistantAskResponse = {
  question: QUESTION,
  answer:
    'Select the roads and potholes category.',
  mode: 'generated',
  reason: null,
  model_name: 'test-model',
  sources: [
    {
      chunk_id: 'road-chunk',
      source: 'road_maintenance.md',
      title: 'Road Maintenance Services',
      section: 'Potholes and damaged roads',
      text: 'Report potholes and damaged roads.',
      score: 0.85,
    },
  ],
  disclaimer:
    'CivicAI is a simulated municipal system.',
}

function renderAssistant() {
  return render(
    <MemoryRouter>
      <AssistantPage />
    </MemoryRouter>,
  )
}

function enterQuestion(
  question = QUESTION,
) {
  fireEvent.change(
    screen.getByLabelText('Your Question'),
    {
      target: {
        value: question,
      },
    },
  )
}

function submitQuestion(
  question = QUESTION,
) {
  enterQuestion(question)

  fireEvent.click(
    screen.getByRole('button', {
      name: 'Ask Assistant',
    }),
  )
}

function deferredResponse() {
  let resolve!: (
    value: AssistantAskResponse,
  ) => void

  const promise =
    new Promise<AssistantAskResponse>(
      (done) => {
        resolve = done
      },
    )

  return {
    promise,
    resolve,
  }
}

beforeEach(() => {
  vi.mocked(assistantService.ask)
    .mockReset()
    .mockResolvedValue(
      generatedResponse,
    )
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

describe('Municipal AI Assistant', () => {
  it('displays the assistant and privacy notice', () => {
    renderAssistant()

    expect(
      screen.getByRole('heading', {
        name: 'Municipal AI Assistant',
      }),
    ).toBeInTheDocument()

    expect(
      screen.getByText(
        /questions may be sent to a configured/i,
      ),
    ).toBeInTheDocument()

    expect(
      screen.getByRole('link', {
        name: 'Open Grievance Chatbot',
      }),
    ).toHaveAttribute(
      'href',
      '/chatbot',
    )
  })

  it('disables submission for invalid short questions', () => {
    renderAssistant()

    const button =
      screen.getByRole('button', {
        name: 'Ask Assistant',
      })

    expect(button).toBeDisabled()

    enterQuestion('Hi')

    expect(button).toBeDisabled()

    enterQuestion('Report potholes')

    expect(button).toBeEnabled()

    expect(
      assistantService.ask,
    ).not.toHaveBeenCalled()
  })

  it('fills the composer using a suggested question', () => {
    renderAssistant()

    fireEvent.click(
      screen.getByRole('button', {
        name: QUESTION,
      }),
    )

    expect(
      screen.getByLabelText(
        'Your Question',
      ),
    ).toHaveValue(QUESTION)

    expect(
      assistantService.ask,
    ).not.toHaveBeenCalled()
  })

  it('displays a generated answer and model name', async () => {
    renderAssistant()

    submitQuestion()

    expect(
      await screen.findByText(
        'AI-generated answer',
      ),
    ).toBeInTheDocument()

    expect(
      screen.getByText(
        generatedResponse.answer,
      ),
    ).toBeInTheDocument()

    expect(
      screen.getByText(
        'Model: test-model',
      ),
    ).toBeInTheDocument()

    expect(
      assistantService.ask,
    ).toHaveBeenCalledWith(
      QUESTION,
      expect.anything(),
    )

    expect(
      screen.getByLabelText(
        'Your Question',
      ),
    ).toHaveValue('')
  })

  it('displays expandable knowledge source details', async () => {
    renderAssistant()

    submitQuestion()

    const sourceHeading =
      await screen.findByText(
        'Source 1: Road Maintenance Services',
      )

    const details =
      sourceHeading.closest('details')

    expect(details).not.toBeNull()

    expect(details).not.toHaveAttribute(
      'open',
    )

    const summary =
      details?.querySelector('summary')

    expect(summary).not.toBeNull()

    if (summary) {
      fireEvent.click(summary)
    }

    expect(details).toHaveAttribute(
      'open',
    )

    expect(
      screen.getByText(
        'Report potholes and damaged roads.',
      ),
    ).toBeInTheDocument()

    expect(
      screen.getByText(
        'Retrieval similarity: 0.850',
      ),
    ).toBeInTheDocument()
  })

  it('clearly labels retrieval-only answers', async () => {
    vi.mocked(assistantService.ask)
      .mockResolvedValueOnce({
        ...generatedResponse,
        mode: 'retrieval_only',
        reason: 'llm_disabled',
        model_name: null,
        answer: 'Relevant knowledge passage.',
      })

    renderAssistant()

    submitQuestion()

    expect(
      await screen.findByText(
        'Knowledge-base answer',
      ),
    ).toBeInTheDocument()

    expect(
      screen.getByText(
        /AI generation is disabled/i,
      ),
    ).toBeInTheDocument()

    expect(
      screen.queryByText(
        'AI-generated answer',
      ),
    ).not.toBeInTheDocument()

    expect(
      screen.queryByText(
        'Model: test-model',
      ),
    ).not.toBeInTheDocument()
  })

  it('handles insufficient context without invented citations', async () => {
    vi.mocked(assistantService.ask)
      .mockResolvedValueOnce({
        ...generatedResponse,
        question: 'Explain quantum mechanics',
        answer: 'Not enough relevant information.',
        mode: 'insufficient_context',
        reason: 'no_relevant_context',
        model_name: null,
        sources: [],
      })

    renderAssistant()

    submitQuestion(
      'Explain quantum mechanics',
    )

    expect(
      await screen.findByText(
        'Insufficient context',
      ),
    ).toBeInTheDocument()

    expect(
      screen.getByText(
        'Not enough relevant information.',
      ),
    ).toBeInTheDocument()

    expect(
      screen.queryByRole('region', {
        name: 'Knowledge sources',
      }),
    ).not.toBeInTheDocument()
  })

  it('retains failed questions and supports explicit retry', async () => {
    vi.mocked(assistantService.ask)
      .mockRejectedValueOnce(
        new Error('Assistant unavailable.'),
      )

    renderAssistant()

    submitQuestion()

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent(
      'Assistant unavailable.',
    )

    expect(
      screen.getByLabelText(
        'Your Question',
      ),
    ).toHaveValue(QUESTION)

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Retry Question',
      }),
    )

    expect(
      await screen.findByText(
        'AI-generated answer',
      ),
    ).toBeInTheDocument()

    expect(
      assistantService.ask,
    ).toHaveBeenCalledTimes(2)
  })

  it('prevents simultaneous duplicate submissions', async () => {
    const pending = deferredResponse()

    vi.mocked(assistantService.ask)
      .mockReturnValueOnce(
        pending.promise,
      )

    renderAssistant()

    submitQuestion()

    expect(
      screen.getByText(
        'Searching municipal knowledge...',
      ),
    ).toBeInTheDocument()

    const input =
      screen.getByLabelText(
        'Your Question',
      )

    expect(input).toBeDisabled()

    const form = input.closest('form')

    if (form) {
      fireEvent.submit(form)
    }

    expect(
      assistantService.ask,
    ).toHaveBeenCalledTimes(1)

    await act(async () => {
      pending.resolve(
        generatedResponse,
      )
    })
  })

  it('cancels requests and ignores late responses', async () => {
    const pending = deferredResponse()

    vi.mocked(assistantService.ask)
      .mockReturnValueOnce(
        pending.promise,
      )

    renderAssistant()

    submitQuestion()

    const signal = vi.mocked(
      assistantService.ask,
    ).mock.calls[0][1]

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Cancel Request',
      }),
    )

    expect(signal?.aborted).toBe(true)

    expect(
      screen.getByText(
        /request cancelled locally/i,
      ),
    ).toBeInTheDocument()

    await act(async () => {
      pending.resolve(
        generatedResponse,
      )
    })

    expect(
      screen.queryByText(
        'AI-generated answer',
      ),
    ).not.toBeInTheDocument()

    expect(
      screen.getByLabelText(
        'Your Question',
      ),
    ).toHaveValue(QUESTION)
  })

  it('keeps completed exchanges and clears the conversation', async () => {
    renderAssistant()

    submitQuestion()

    await screen.findByText(
      'AI-generated answer',
    )

    vi.mocked(assistantService.ask)
      .mockResolvedValueOnce({
        ...generatedResponse,
        question: 'Can I reopen a complaint?',
        answer:
          'Resolved complaints can be reopened.',
      })

    submitQuestion(
      'Can I reopen a complaint?',
    )

    await screen.findByText(
      'Resolved complaints can be reopened.',
    )

    expect(
      screen.getAllByRole('article', {
        name: 'Assistant response',
      }),
    ).toHaveLength(2)

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Clear Conversation',
      }),
    )

    expect(
      screen.queryAllByRole('article', {
        name: 'Assistant response',
      }),
    ).toHaveLength(0)

    expect(
      screen.getByText(
        'How can we help you?',
      ),
    ).toBeInTheDocument()
  })

  it('aborts outstanding requests when unmounted', async () => {
    const pending = deferredResponse()

    vi.mocked(assistantService.ask)
      .mockReturnValueOnce(
        pending.promise,
      )

    const { unmount } =
      renderAssistant()

    submitQuestion()

    await waitFor(() => {
      expect(
        assistantService.ask,
      ).toHaveBeenCalledTimes(1)
    })

    const signal = vi.mocked(
      assistantService.ask,
    ).mock.calls[0][1]

    unmount()

    expect(signal?.aborted).toBe(true)

    await act(async () => {
      pending.resolve(
        generatedResponse,
      )
    })
  })
})