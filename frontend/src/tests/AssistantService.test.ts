// @vitest-environment jsdom

import {
  beforeEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest'

import {
  apiRequest,
} from '../services/api'

import {
  assistantService,
} from '../services/assistantService'

import type {
  AssistantAskResponse,
} from '../types/assistant'

vi.mock('../services/api', () => ({
  apiRequest: vi.fn(),
}))

const response: AssistantAskResponse = {
  question: 'How do I report potholes?',
  answer: 'Select the roads and potholes category.',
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
  disclaimer: 'Simulated municipal guidance.',
}

beforeEach(() => {
  vi.mocked(apiRequest)
    .mockReset()
    .mockResolvedValue(response)
})

describe('Municipal assistant API service', () => {
  it('posts a trimmed question to the assistant endpoint', async () => {
    const result =
      await assistantService.ask(
        '  How do I report potholes?  ',
      )

    expect(apiRequest).toHaveBeenCalledWith(
      '/assistant/ask',
      {
        method: 'POST',
        body: JSON.stringify({
          question: 'How do I report potholes?',
        }),
        signal: undefined,
      },
    )

    expect(result).toEqual(response)
  })

  it('forwards the request cancellation signal', async () => {
    const controller =
      new AbortController()

    await assistantService.ask(
      'Report potholes',
      controller.signal,
    )

    expect(apiRequest).toHaveBeenCalledWith(
      '/assistant/ask',
      {
        method: 'POST',
        body: JSON.stringify({
          question: 'Report potholes',
        }),
        signal: controller.signal,
      },
    )
  })

  it.each([
    ['blank question', '   '],
    ['short question', 'Hi'],
    ['oversized question', 'x'.repeat(1001)],
  ])('rejects %s', async (_label, question) => {
    await expect(
      assistantService.ask(question),
    ).rejects.toThrow()

    expect(apiRequest).not.toHaveBeenCalled()
  })

  it('propagates backend errors', async () => {
    vi.mocked(apiRequest)
      .mockRejectedValueOnce(
        new Error(
          'Municipal assistant unavailable.',
        ),
      )

    await expect(
      assistantService.ask(
        'Report potholes',
      ),
    ).rejects.toThrow(
      'Municipal assistant unavailable.',
    )
  })
})