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
  waitFor,
} from '@testing-library/react'

import '@testing-library/jest-dom/vitest'

import AttachmentUpload from
  '../components/attachments/AttachmentUpload'

import AttachmentCard from
  '../components/attachments/AttachmentCard'

import ComplaintAttachments from
  '../components/attachments/ComplaintAttachments'

import {
  attachmentService,
} from '../services/attachmentService'

import {
  MAX_ATTACHMENT_BYTES,
  validateAttachmentFile,
} from '../types/attachment'

import type {
  ComplaintAttachment,
} from '../types/attachment'

vi.mock('../services/attachmentService', () => ({
  attachmentService: {
    list: vi.fn(),
    upload: vi.fn(),
    download: vi.fn(),
  },
}))

const attachment: ComplaintAttachment = {
  id: '84344aef-c4cf-46fa-b42e-12f903ba358a',
  complaint_id: 1,
  uploaded_by: 2,
  kind: 'complaint_evidence',
  content_type: 'image/png',
  size_bytes: 1024,
  width: 640,
  height: 480,
  created_at: '2026-12-15T00:00:00Z',
}

const createObjectURL = vi.fn(
  (_blob: Blob) => 'blob:test-image',
)

const revokeObjectURL = vi.fn()

const originalCreateObjectURL =
  Object.getOwnPropertyDescriptor(
    URL,
    'createObjectURL',
  )

const originalRevokeObjectURL =
  Object.getOwnPropertyDescriptor(
    URL,
    'revokeObjectURL',
  )

function makeFile(
  name = 'evidence.png',
  type = 'image/png',
  size = 100,
): File {
  return new File(
    [new Uint8Array(size)],
    name,
    { type },
  )
}

function selectImage(
  file = makeFile(),
) {
  fireEvent.change(
    screen.getByLabelText('Evidence Image'),
    {
      target: {
        files: [file],
      },
    },
  )
}

function renderUpload(
  onUploaded = vi.fn(),
) {
  return render(
    <AttachmentUpload
      complaintId={1}
      kind="complaint_evidence"
      onUploaded={onUploaded}
    />,
  )
}

beforeEach(() => {
  createObjectURL.mockClear()
  revokeObjectURL.mockClear()

  Object.defineProperty(
    URL,
    'createObjectURL',
    {
      configurable: true,
      writable: true,
      value: createObjectURL,
    },
  )

  Object.defineProperty(
    URL,
    'revokeObjectURL',
    {
      configurable: true,
      writable: true,
      value: revokeObjectURL,
    },
  )

  vi.mocked(
    attachmentService.list,
  ).mockReset().mockResolvedValue([])

  vi.mocked(
    attachmentService.upload,
  ).mockReset().mockResolvedValue(
    attachment,
  )

  vi.mocked(
    attachmentService.download,
  ).mockReset().mockResolvedValue(
    new Blob(
      ['image-data'],
      {
        type: 'image/png',
      },
    ),
  )
})

afterEach(() => {
  cleanup()

  if (originalCreateObjectURL) {
    Object.defineProperty(
      URL,
      'createObjectURL',
      originalCreateObjectURL,
    )
  } else {
    Reflect.deleteProperty(
      URL,
      'createObjectURL',
    )
  }

  if (originalRevokeObjectURL) {
    Object.defineProperty(
      URL,
      'revokeObjectURL',
      originalRevokeObjectURL,
    )
  } else {
    Reflect.deleteProperty(
      URL,
      'revokeObjectURL',
    )
  }

  vi.restoreAllMocks()
})

describe('Evidence file validation', () => {
  it('accepts supported image files', () => {
    expect(
      validateAttachmentFile(
        makeFile(),
      ),
    ).toBeNull()

    expect(
      validateAttachmentFile(
        makeFile(
          'photo.jpg',
          'image/jpeg',
        ),
      ),
    ).toBeNull()

    expect(
      validateAttachmentFile(
        makeFile(
          'photo.webp',
          'image/webp',
        ),
      ),
    ).toBeNull()
  })

  it('rejects empty image files', () => {
    expect(
      validateAttachmentFile(
        makeFile(
          'empty.png',
          'image/png',
          0,
        ),
      ),
    ).toBe('Image file is empty.')
  })

  it('rejects oversized image files', () => {
    expect(
      validateAttachmentFile(
        makeFile(
          'large.png',
          'image/png',
          MAX_ATTACHMENT_BYTES + 1,
        ),
      ),
    ).toBe(
      'Image must not exceed 5 MiB.',
    )
  })

  it('rejects unsupported file types', () => {
    expect(
      validateAttachmentFile(
        makeFile(
          'document.pdf',
          'application/pdf',
        ),
      ),
    ).toContain(
      'Only JPEG, PNG and WebP',
    )
  })
})

describe('Complaint evidence gallery', () => {
  it('displays the empty evidence state', async () => {
    render(
      <ComplaintAttachments
        complaintId={1}
        uploadKind="complaint_evidence"
      />,
    )

    expect(
      await screen.findByText(
        'No evidence available',
      ),
    ).toBeInTheDocument()
  })

  it('hides uploading in read-only mode', async () => {
    render(
      <ComplaintAttachments
        complaintId={1}
      />,
    )

    await screen.findByText(
      'No evidence available',
    )

    expect(
      screen.queryByLabelText(
        'Evidence Image',
      ),
    ).not.toBeInTheDocument()

    expect(
      screen.getByText(
        /evidence is read-only/i,
      ),
    ).toBeInTheDocument()
  })

  it('displays attachment metadata without downloading images', async () => {
    vi.mocked(
      attachmentService.list,
    ).mockResolvedValueOnce([
      attachment,
    ])

    render(
      <ComplaintAttachments
        complaintId={1}
      />,
    )

    expect(
      await screen.findByText(
        'Complaint Evidence',
      ),
    ).toBeInTheDocument()

    expect(
      screen.getByText(/640 × 480/),
    ).toBeInTheDocument()

    expect(
      attachmentService.download,
    ).not.toHaveBeenCalled()
  })

  it('recovers from an attachment list error', async () => {
    vi.mocked(
      attachmentService.list,
    ).mockRejectedValueOnce(
      new Error('Evidence unavailable.'),
    )

    render(
      <ComplaintAttachments
        complaintId={1}
      />,
    )

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent(
      'Evidence unavailable.',
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Retry Evidence',
      }),
    )

    expect(
      await screen.findByText(
        'No evidence available',
      ),
    ).toBeInTheDocument()
  })

  it('requests the next attachment page', async () => {
    const records = Array.from(
      { length: 13 },
      (_, index) => ({
        ...attachment,
        id: `attachment-${index}`,
      }),
    )

    vi.mocked(
      attachmentService.list,
    ).mockResolvedValueOnce(records)

    render(
      <ComplaintAttachments
        complaintId={1}
      />,
    )

    fireEvent.click(
      await screen.findByRole('button', {
        name: 'Next',
      }),
    )

    await waitFor(() => {
      expect(
        attachmentService.list,
      ).toHaveBeenLastCalledWith(
        1,
        {
          skip: 12,
          limit: 13,
        },
        expect.anything(),
      )
    })
  })
})

describe('Evidence image upload', () => {
  it('previews a selected image before uploading', async () => {
    renderUpload()

    selectImage()

    expect(
      await screen.findByRole('img', {
        name: 'Selected evidence preview',
      }),
    ).toHaveAttribute(
      'src',
      'blob:test-image',
    )

    expect(
      attachmentService.upload,
    ).not.toHaveBeenCalled()
  })

  it('uploads selected evidence successfully', async () => {
    const onUploaded = vi.fn()

    renderUpload(onUploaded)

    const file = makeFile()

    selectImage(file)

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Upload Evidence',
      }),
    )

    expect(
      await screen.findByText(
        'Evidence uploaded successfully.',
      ),
    ).toBeInTheDocument()

    expect(
      attachmentService.upload,
    ).toHaveBeenCalledWith(
      1,
      file,
      'complaint_evidence',
      expect.anything(),
    )

    expect(
      onUploaded,
    ).toHaveBeenCalledTimes(1)

    expect(
      screen.getByRole('button', {
        name: 'Upload Evidence',
      }),
    ).toBeDisabled()
  })

  it('displays upload failures', async () => {
    vi.mocked(
      attachmentService.upload,
    ).mockRejectedValueOnce(
      new Error('Upload failed.'),
    )

    const onUploaded = vi.fn()

    renderUpload(onUploaded)

    selectImage()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Upload Evidence',
      }),
    )

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent(
      'Upload failed.',
    )

    expect(
      onUploaded,
    ).not.toHaveBeenCalled()
  })

  it('removes a selected image and releases its preview', async () => {
    renderUpload()

    selectImage()

    await screen.findByRole('img', {
      name: 'Selected evidence preview',
    })

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Remove Image',
      }),
    )

    expect(
      screen.queryByRole('img', {
        name: 'Selected evidence preview',
      }),
    ).not.toBeInTheDocument()

    expect(
      revokeObjectURL,
    ).toHaveBeenCalledWith(
      'blob:test-image',
    )

    expect(
      screen.getByRole('button', {
        name: 'Upload Evidence',
      }),
    ).toBeDisabled()
  })
})

describe('Protected evidence preview', () => {
  it('retrieves an image only after explicit user action', async () => {
    render(
      <AttachmentCard
        attachment={attachment}
      />,
    )

    expect(
      attachmentService.download,
    ).not.toHaveBeenCalled()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'View Image',
      }),
    )

    expect(
      await screen.findByRole('img', {
        name: 'Complaint Evidence',
      }),
    ).toHaveAttribute(
      'src',
      'blob:test-image',
    )

    expect(
      attachmentService.download,
    ).toHaveBeenCalledWith(
      1,
      attachment.id,
      expect.anything(),
    )
  })

  it('releases the protected image when hidden', async () => {
    render(
      <AttachmentCard
        attachment={attachment}
      />,
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'View Image',
      }),
    )

    await screen.findByRole('img', {
      name: 'Complaint Evidence',
    })

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Hide Image',
      }),
    )

    expect(
      revokeObjectURL,
    ).toHaveBeenCalledWith(
      'blob:test-image',
    )

    expect(
      screen.queryByRole('img', {
        name: 'Complaint Evidence',
      }),
    ).not.toBeInTheDocument()
  })

  it('allows retrying a failed protected image request', async () => {
    vi.mocked(
      attachmentService.download,
    ).mockRejectedValueOnce(
      new Error('Image unavailable.'),
    )

    render(
      <AttachmentCard
        attachment={attachment}
      />,
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'View Image',
      }),
    )

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent(
      'Image unavailable.',
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Retry Image',
      }),
    )

    expect(
      await screen.findByRole('img', {
        name: 'Complaint Evidence',
      }),
    ).toBeInTheDocument()
  })
})