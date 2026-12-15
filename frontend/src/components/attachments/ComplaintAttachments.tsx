import {
  useEffect,
  useState,
} from 'react'

import {
  Camera,
  RefreshCw,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react'

import AttachmentUpload from './AttachmentUpload'
import AttachmentCard from './AttachmentCard'

import {
  attachmentService,
} from '../../services/attachmentService'

import type {
  AttachmentKind,
  ComplaintAttachment,
} from '../../types/attachment'

interface ComplaintAttachmentsProps {
  complaintId: number
  uploadKind?: AttachmentKind
}

const PAGE_SIZE = 12

function EvidenceWorkspace({
  complaintId,
  uploadKind,
}: ComplaintAttachmentsProps) {
  const [attachments, setAttachments] =
    useState<ComplaintAttachment[]>([])

  const [loading, setLoading] =
    useState(true)

  const [error, setError] =
    useState('')

  const [page, setPage] =
    useState(0)

  const [hasNext, setHasNext] =
    useState(false)

  const [reload, setReload] =
    useState(0)

  useEffect(() => {
    const controller =
      new AbortController()

    setLoading(true)
    setError('')

    attachmentService.list(
      complaintId,
      {
        skip: page * PAGE_SIZE,
        limit: PAGE_SIZE + 1,
      },
      controller.signal,
    )
      .then((result) => {
        if (controller.signal.aborted) {
          return
        }

        if (!Array.isArray(result)) {
          throw new Error(
            'Invalid attachment list response.',
          )
        }

        setHasNext(
          result.length > PAGE_SIZE,
        )

        setAttachments(
          result.slice(0, PAGE_SIZE),
        )
      })
      .catch((err: unknown) => {
        if (!controller.signal.aborted) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to load evidence.',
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
    }
  }, [
    complaintId,
    page,
    reload,
  ])

  function refreshGallery() {
    setPage(0)

    setReload((n) => n + 1)
  }

  return (
    <section
      className="content-card attachment-workspace"
      aria-label="Photographic evidence"
    >
      <div className="attachment-section-heading">
        <div className="attachment-heading">
          <Camera size={24} />

          <div>
            <h2>Photographic Evidence</h2>

            <small>
              Complaint and resolution photographs
            </small>
          </div>
        </div>

        <button
          type="button"
          className="button button-outline"
          disabled={loading}
          onClick={refreshGallery}
        >
          <RefreshCw size={17} />
          Refresh Evidence
        </button>
      </div>

      {uploadKind ? (
        <AttachmentUpload
          key={uploadKind}
          complaintId={complaintId}
          kind={uploadKind}
          onUploaded={refreshGallery}
        />
      ) : (
        <p className="attachment-readonly-note">
          Evidence is read-only for your role
          or the current complaint status.
        </p>
      )}

      <div className="attachment-gallery-heading">
        <h3>Uploaded Evidence</h3>
      </div>

      {loading ? (
        <div
          className="page-state"
          role="status"
        >
          Loading evidence...
        </div>
      ) : error ? (
        <div className="page-state">
          <p role="alert">{error}</p>

          <button
            type="button"
            className="button button-outline"
            onClick={refreshGallery}
          >
            Retry Evidence
          </button>
        </div>
      ) : (
        <>
          {attachments.length === 0 ? (
            <div className="attachment-empty-state">
              <Camera size={36} />

              <h4>No evidence available</h4>

              <p>
                Uploaded complaint and resolution
                photographs will appear here.
              </p>
            </div>
          ) : (
            <div className="attachment-gallery">
              {attachments.map(
                (attachment) => (
                  <AttachmentCard
                    key={attachment.id}
                    attachment={attachment}
                  />
                ),
              )}
            </div>
          )}

          {(page > 0 || hasNext) && (
            <div className="pagination">
              <button
                type="button"
                className="button button-outline"
                disabled={page === 0}
                onClick={() =>
                  setPage((n) => n - 1)
                }
              >
                <ChevronLeft size={17} />
                Previous
              </button>

              <span>Page {page + 1}</span>

              <button
                type="button"
                className="button button-outline"
                disabled={!hasNext}
                onClick={() =>
                  setPage((n) => n + 1)
                }
              >
                Next
                <ChevronRight size={17} />
              </button>
            </div>
          )}
        </>
      )}
    </section>
  )
}

export default function ComplaintAttachments(
  props: ComplaintAttachmentsProps,
) {
  return (
    <EvidenceWorkspace
      key={props.complaintId}
      {...props}
    />
  )
}