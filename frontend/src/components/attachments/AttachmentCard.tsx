import {
  useEffect,
  useState,
} from 'react'

import {
  ImageIcon,
  Eye,
  EyeOff,
  Clock,
} from 'lucide-react'

import {
  attachmentService,
} from '../../services/attachmentService'

import {
  ATTACHMENT_KIND_LABELS,
  formatAttachmentSize,
} from '../../types/attachment'

import type {
  ComplaintAttachment,
} from '../../types/attachment'

interface AttachmentCardProps {
  attachment: ComplaintAttachment
}

export default function AttachmentCard({
  attachment,
}: AttachmentCardProps) {
  const [expanded, setExpanded] =
    useState(false)

  const [imageUrl, setImageUrl] =
    useState('')

  const [loading, setLoading] =
    useState(false)

  const [error, setError] =
    useState('')

  const [reload, setReload] =
    useState(0)

  useEffect(() => {
    if (!expanded) {
      setImageUrl('')
      setError('')
      setLoading(false)
      return
    }

    const controller =
      new AbortController()

    let objectUrl: string | null = null

    setLoading(true)
    setError('')
    setImageUrl('')

    attachmentService.download(
      attachment.complaint_id,
      attachment.id,
      controller.signal,
    )
      .then((blob) => {
        if (controller.signal.aborted) {
          return
        }

        objectUrl = URL.createObjectURL(blob)

        setImageUrl(objectUrl)
      })
      .catch((err: unknown) => {
        if (!controller.signal.aborted) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to retrieve image.',
          )
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false)
        }
      })

    return () => {
      controller.abort()

      if (objectUrl) {
        URL.revokeObjectURL(objectUrl)
      }
    }
  }, [
    expanded,
    attachment.id,
    attachment.complaint_id,
    reload,
  ])

  const label =
    ATTACHMENT_KIND_LABELS[attachment.kind]

  return (
    <article className="attachment-card">
      <div className="attachment-card-image">
        {expanded && imageUrl ? (
          <img
            src={imageUrl}
            alt={label}
            onError={() => {
              setImageUrl('')
              setError(
                'Image could not be displayed.',
              )
            }}
          />
        ) : (
          <div className="attachment-image-placeholder">
            <ImageIcon size={36} />

            <small>
              {loading
                ? 'Loading image...'
                : 'Protected image'}
            </small>
          </div>
        )}
      </div>

      <div className="attachment-card-content">
        <span
          className={
            `attachment-kind attachment-${attachment.kind}`
          }
        >
          {label}
        </span>

        <p className="attachment-image-meta">
          {attachment.width} × {attachment.height}
          {' · '}
          {formatAttachmentSize(
            attachment.size_bytes,
          )}
        </p>

        <small className="attachment-uploader">
          Uploaded by user #{attachment.uploaded_by}
        </small>

        <small className="attachment-date">
          <Clock size={14} />

          {new Date(
            attachment.created_at,
          ).toLocaleString('en-IN')}
        </small>

        {error && (
          <>
            <p
              className="form-error"
              role="alert"
            >
              {error}
            </p>

            <button
              type="button"
              className="button button-outline"
              onClick={() =>
                setReload((n) => n + 1)
              }
            >
              Retry Image
            </button>
          </>
        )}

        <button
          type="button"
          className="button button-outline"
          aria-expanded={expanded}
          onClick={() =>
            setExpanded((value) => !value)
          }
        >
          {expanded ? (
            <>
              <EyeOff size={17} />
              Hide Image
            </>
          ) : (
            <>
              <Eye size={17} />
              View Image
            </>
          )}
        </button>
      </div>
    </article>
  )
}