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
  apiRequest,
  tokenStorage,
  AUTH_EXPIRED_EVENT,
} from '../services/api'

import {
  attachmentService,
} from '../services/attachmentService'

vi.mock('../services/api', () => ({
  apiRequest: vi.fn(),

  tokenStorage: {
    get: vi.fn(),
    set: vi.fn(),
    clear: vi.fn(),
  },

  AUTH_EXPIRED_EVENT: 'auth-expired-test',
}))

const fetchMock = vi.fn<typeof fetch>()

const attachmentId =
  '84344aef-c4cf-46fa-b42e-12f903ba358a'

const attachment = {
  id: attachmentId,
  complaint_id: 1,
  uploaded_by: 2,
  kind: 'complaint_evidence',
  content_type: 'image/png',
  size_bytes: 100,
  width: 32,
  height: 32,
  created_at: '2026-12-15T00:00:00Z',
}

function jsonResponse(
  data: unknown,
  status = 200,
): Response {
  return new Response(
    JSON.stringify(data),
    {
      status,
      headers: {
        'Content-Type': 'application/json',
      },
    },
  )
}

beforeEach(() => {
  vi.clearAllMocks()

  fetchMock.mockReset()

  vi.mocked(
    tokenStorage.get,
  ).mockReturnValue('test-token')

  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

describe('Attachment API service', () => {
  it('requests paginated attachment metadata', async () => {
    vi.mocked(
      apiRequest,
    ).mockResolvedValue([attachment])

    const controller =
      new AbortController()

    const result =
      await attachmentService.list(
        1,
        {
          skip: 12,
          limit: 13,
        },
        controller.signal,
      )

    expect(apiRequest).toHaveBeenCalledWith(
      '/complaints/1/attachments?skip=12&limit=13',
      {
        signal: controller.signal,
      },
    )

    expect(result).toEqual([attachment])
  })

  it('uploads an authenticated multipart image', async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(attachment, 201),
    )

    const file = new File(
      ['image-data'],
      'evidence.png',
      {
        type: 'image/png',
      },
    )

    const result =
      await attachmentService.upload(
        1,
        file,
        'complaint_evidence',
      )

    const [url, options] =
      fetchMock.mock.calls[0]

    expect(String(url)).toMatch(
      /\/complaints\/1\/attachments$/,
    )

    expect(options?.method).toBe('POST')

    const headers =
      new Headers(options?.headers)

    expect(
      headers.get('Authorization'),
    ).toBe('Bearer test-token')

    // Browser must generate the multipart boundary.
    expect(
      headers.has('Content-Type'),
    ).toBe(false)

    expect(
      options?.body,
    ).toBeInstanceOf(FormData)

    const formData =
      options?.body as FormData

    expect(
      formData.get('kind'),
    ).toBe('complaint_evidence')

    expect(
      (formData.get('file') as File).name,
    ).toBe('evidence.png')

    expect(result).toEqual(attachment)
  })

  it('downloads an authenticated image blob', async () => {
    fetchMock.mockResolvedValueOnce(
      new Response(
        new Uint8Array([1, 2, 3]),
        {
          status: 200,
          headers: {
            'Content-Type': 'image/png',
          },
        },
      ),
    )

    const result =
      await attachmentService.download(
        1,
        attachmentId,
      )

    const [url, options] =
      fetchMock.mock.calls[0]

    expect(String(url)).toContain(
      `/complaints/1/attachments/${attachmentId}`,
    )

    expect(
      new Headers(
        options?.headers,
      ).get('Authorization'),
    ).toBe('Bearer test-token')

    expect(result.type).toBe('image/png')
    expect(result.size).toBe(3)
  })

  it('rejects unexpected download content types', async () => {
    fetchMock.mockResolvedValueOnce(
      new Response(
        '<html>Unexpected response</html>',
        {
          headers: {
            'Content-Type': 'text/html',
          },
        },
      ),
    )

    await expect(
      attachmentService.download(
        1,
        attachmentId,
      ),
    ).rejects.toThrow(
      'Unexpected attachment image format.',
    )
  })

  it('displays backend upload errors', async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse(
        {
          error: {
            message: 'Image must not exceed 5 MiB.',
          },
        },
        413,
      ),
    )

    const file = new File(
      ['image-data'],
      'evidence.png',
      {
        type: 'image/png',
      },
    )

    await expect(
      attachmentService.upload(
        1,
        file,
        'complaint_evidence',
      ),
    ).rejects.toThrow(
      'Image must not exceed 5 MiB.',
    )
  })

  it('does not request images without authentication', async () => {
    vi.mocked(
      tokenStorage.get,
    ).mockReturnValue(null)

    await expect(
      attachmentService.download(
        1,
        attachmentId,
      ),
    ).rejects.toThrow(
      'Please sign in to access attachments.',
    )

    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('clears an expired authentication token', async () => {
    const dispatchSpy =
      vi.spyOn(window, 'dispatchEvent')

    fetchMock.mockResolvedValueOnce(
      jsonResponse(
        {
          detail: 'Authentication expired.',
        },
        401,
      ),
    )

    await expect(
      attachmentService.download(
        1,
        attachmentId,
      ),
    ).rejects.toThrow(
      'Authentication expired.',
    )

    expect(
      tokenStorage.clear,
    ).toHaveBeenCalledTimes(1)

    expect(dispatchSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        type: AUTH_EXPIRED_EVENT,
      }),
    )
  })

  it('does not clear a newer authentication token', async () => {
    fetchMock.mockImplementationOnce(
      async () => {
        vi.mocked(
          tokenStorage.get,
        ).mockReturnValue('new-token')

        return jsonResponse(
          {
            detail: 'Authentication expired.',
          },
          401,
        )
      },
    )

    await expect(
      attachmentService.download(
        1,
        attachmentId,
      ),
    ).rejects.toThrow(
      'Authentication expired.',
    )

    expect(
      tokenStorage.clear,
    ).not.toHaveBeenCalled()
  })
})