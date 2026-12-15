import {
  useEffect,
  useRef,
  useState,
} from 'react'

import {
  Camera,
  ImagePlus,
  Upload,
  X,
} from 'lucide-react'

import {
  attachmentService,
} from '../../services/attachmentService'

import {
  ATTACHMENT_KIND_LABELS,
  formatAttachmentSize,
  validateAttachmentFile,
} from '../../types/attachment'

import type {
  AttachmentKind,
} from '../../types/attachment'

interface AttachmentUploadProps {
  complaintId: number
  kind: AttachmentKind
  onUploaded: () => void
}

export default function AttachmentUpload({
  complaintId,
  kind,
  onUploaded,
}: AttachmentUploadProps) {
  const [file, setFile] =
    useState<File | null>(null)

  const [previewUrl, setPreviewUrl] =
    useState('')

  const [uploading, setUploading] =
    useState(false)

  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const inputRef =
    useRef<HTMLInputElement>(null)

  const requestRef =
    useRef<AbortController | null>(null)

  useEffect(() => {
    return () => {
      requestRef.current?.abort()
    }
  }, [])

  useEffect(() => {
    if (!file) {
      setPreviewUrl('')
      return
    }

    const url = URL.createObjectURL(file)

    setPreviewUrl(url)

    return () => {
      URL.revokeObjectURL(url)
    }
  }, [file])

  function clearSelection() {
    setFile(null)

    if (inputRef.current) {
      inputRef.current.value = ''
    }
  }

  function selectFile(
    selected: File | undefined,
  ) {
    if (requestRef.current) return

    setError('')
    setSuccess('')

    if (!selected) {
      clearSelection()
      return
    }

    const validationError =
      validateAttachmentFile(selected)

    if (validationError) {
      clearSelection()
      setError(validationError)
      return
    }

    setFile(selected)
  }

  async function uploadFile() {
    if (
      !file ||
      requestRef.current
    ) {
      return
    }

    const controller =
      new AbortController()

    requestRef.current = controller

    setUploading(true)
    setError('')
    setSuccess('')

    try {
      await attachmentService.upload(
        complaintId,
        file,
        kind,
        controller.signal,
      )

      if (controller.signal.aborted) {
        return
      }

      clearSelection()

      setSuccess(
        'Evidence uploaded successfully.',
      )

      onUploaded()

    } catch (err) {
      if (!controller.signal.aborted) {
        const message =
          err instanceof Error
            ? err.message
            : 'Unable to upload evidence.'

        setError(
          `${message} Refresh the evidence gallery ` +
          'before retrying if the upload outcome is uncertain.',
        )
      }

    } finally {
      if (
        requestRef.current === controller
      ) {
        requestRef.current = null

        if (!controller.signal.aborted) {
          setUploading(false)
        }
      }
    }
  }

  return (
    <section
      className="attachment-upload"
      aria-label="Upload photographic evidence"
    >
      <div className="attachment-heading">
        <Camera size={22} />

        <div>
          <h3>
            Upload {ATTACHMENT_KIND_LABELS[kind]}
          </h3>

          <small>
            JPEG, PNG or WebP · Maximum 5 MiB
          </small>
        </div>
      </div>

      {error && (
        <p
          className="form-error"
          role="alert"
        >
          {error}
        </p>
      )}

      {success && (
        <p
          className="success-message"
          role="status"
        >
          {success}
        </p>
      )}

      <div className="attachment-file-field">
        <label htmlFor="evidence-image">
          Evidence Image
        </label>

        <input
          ref={inputRef}
          id="evidence-image"
          type="file"
          accept="image/jpeg,image/png,image/webp"
          disabled={uploading}
          onChange={(event) =>
            selectFile(
              event.target.files?.[0],
            )
          }
        />
      </div>

      {file ? (
        <div className="attachment-local-preview">
          {previewUrl && (
            <img
              src={previewUrl}
              alt="Selected evidence preview"
            />
          )}

          <div className="attachment-file-info">
            <strong>{file.name}</strong>

            <small>
              {formatAttachmentSize(file.size)}
            </small>
          </div>

          <button
            type="button"
            className="button button-outline"
            disabled={uploading}
            onClick={() => {
              clearSelection()
              setError('')
            }}
          >
            <X size={17} />
            Remove Image
          </button>
        </div>
      ) : (
        <div className="attachment-empty-preview">
          <ImagePlus size={36} />

          <p>
            Select a photograph to preview
            it before uploading.
          </p>
        </div>
      )}

      <button
        type="button"
        className="button button-primary"
        disabled={!file || uploading}
        onClick={() => void uploadFile()}
      >
        <Upload size={18} />

        {uploading
          ? 'Uploading...'
          : 'Upload Evidence'}
      </button>

      <p className="attachment-privacy-note">
        Upload only relevant photographs.
        Avoid faces, identity documents,
        vehicle registration numbers and
        unrelated private information.
      </p>
    </section>
  )
}