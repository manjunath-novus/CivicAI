export type AttachmentKind =
  | 'complaint_evidence'
  | 'resolution_evidence'

export interface ComplaintAttachment {
  id: string
  complaint_id: number
  uploaded_by: number
  kind: AttachmentKind
  content_type: string
  size_bytes: number
  width: number
  height: number
  created_at: string
}

export interface AttachmentFilters {
  skip?: number
  limit?: number
}

export const MAX_ATTACHMENT_BYTES =
  5 * 1024 * 1024

export const SUPPORTED_IMAGE_TYPES = [
  'image/jpeg',
  'image/png',
  'image/webp',
] as const

export const ATTACHMENT_KIND_LABELS:
  Record<AttachmentKind, string> = {
    complaint_evidence: 'Complaint Evidence',
    resolution_evidence: 'Resolution Evidence',
  }

export function validateAttachmentFile(
  file: File,
): string | null {
  if (file.size === 0) {
    return 'Image file is empty.'
  }

  if (file.size > MAX_ATTACHMENT_BYTES) {
    return 'Image must not exceed 5 MiB.'
  }

  const supported =
    SUPPORTED_IMAGE_TYPES.some(
      (type) => type === file.type,
    )

  if (!supported) {
    return (
      'Only JPEG, PNG and WebP images ' +
      'are supported.'
    )
  }

  return null
}

export function formatAttachmentSize(
  bytes: number,
): string {
  if (bytes < 1024) {
    return `${bytes} B`
  }

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KiB`
  }

  return (
    `${(bytes / (1024 * 1024)).toFixed(1)} MiB`
  )
}