import { useState } from 'react'
import type { FormEvent } from 'react'
import CategorySuggestion from '../components/CategorySuggestion'

import {
  ArrowLeft,
  ClipboardPlus,
  Info,
  Send,
} from 'lucide-react'

import LocationPicker from '../components/maps/LocationPicker'

import type {
  Coordinates,
} from '../types/location'

import {
  Link,
  useNavigate,
} from 'react-router-dom'

import {
  complaintService,
} from '../services/complaintService'

import {
  CATEGORY_LABELS,
} from '../types/complaint'

import type {
  ComplaintCategory,
} from '../types/complaint'

export default function CreateComplaintPage() {
  const navigate = useNavigate()

  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [address, setAddress] = useState('')

  const [category, setCategory] =
    useState<ComplaintCategory | ''>('')

  const [coordinates, setCoordinates] =
  useState<Coordinates | null>(null)

  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    if (submitting) return

    setError('')

    if (!category) {
      setError('Please select a complaint category.')
      return
    }

    if (title.trim().length < 5) {
      setError('Title must contain at least 5 characters.')
      return
    }

    if (description.trim().length < 20) {
      setError(
        'Description must contain at least 20 characters.',
      )
      return
    }

    if (address.trim().length < 5) {
      setError('Please provide a valid location address.')
      return
    }

    setSubmitting(true)

    try {
      const complaint = await complaintService.create({
  title: title.trim(),
  description: description.trim(),
  category,
  address: address.trim(),
  ...(coordinates
    ? {
        latitude: coordinates.latitude,
        longitude: coordinates.longitude,
      }
    : {}),
})

      navigate(`/complaints/${complaint.id}`, {
        replace: true,
        state: { created: true },
      })
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to register your complaint.',
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="container dashboard-page">
      <Link className="back-link" to="/complaints">
        <ArrowLeft size={18} />
        Back to My Complaints
      </Link>

      <div className="page-heading">
        <div>
          <h1>Register Complaint</h1>

          <p className="muted-text">
            Describe the municipal issue you want to report.
          </p>
        </div>
      </div>

      <div className="complaint-form-layout">
        <div className="content-card">
          <div className="feature-icon">
            <ClipboardPlus size={25} />
          </div>

          <h2>Complaint Information</h2>

          {error && (
            <div className="form-error" role="alert">
              {error}
            </div>
          )}

          <form
            className="auth-form"
            onSubmit={handleSubmit}
          >
            <div className="form-field">
              <label htmlFor="category">
                Complaint category
              </label>

              <select
                id="category"
                value={category}
                onChange={(event) =>
                  setCategory(
                    event.target.value as ComplaintCategory | '',
                  )
                }
                required
              >
                <option value="">
                  Select a category
                </option>

                {Object.entries(CATEGORY_LABELS).map(
                  ([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ),
                )}
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="title">
                Complaint title
              </label>

              <input
                id="title"
                placeholder="Example: Large pothole near junction"
                value={title}
                onChange={(event) =>
                  setTitle(event.target.value)
                }
                minLength={5}
                maxLength={200}
                required
              />
            </div>

            <div className="form-field">
              <label htmlFor="description">
                Description
              </label>

              <textarea
                id="description"
                rows={6}
                value={description}
                onChange={(event) =>
                  setDescription(event.target.value)
                }
                placeholder="Describe the problem in detail..."
                minLength={20}
                maxLength={5000}
                required
              />

              <small>
                {description.length}/5000 characters
              </small>
            </div>

            <CategorySuggestion
                description={description}
                onAccept={setCategory}
            />
            <div className="form-field">
              <label htmlFor="address">
                Location address
              </label>

              <textarea
                id="address"
                rows={3}
                value={address}
                onChange={(event) =>
                  setAddress(event.target.value)
                }
                placeholder="Street, locality and nearby landmark"
                minLength={5}
                maxLength={500}
                required
              />
            </div>
            <LocationPicker
              coordinates={coordinates}
               onChange={setCoordinates}
            />

            <button
              type="submit"
              className="button button-primary"
              disabled={submitting}
            >
              <Send size={18} />

              {submitting
                ? 'Submitting...'
                : 'Submit Complaint'}
            </button>
          </form>
        </div>

        <aside className="content-card guidance-card">
          <Info size={25} />

          <h3>Before submitting</h3>

          <ul>
            <li>Select the appropriate category.</li>
            <li>Provide a clear and specific description.</li>
            <li>Include an accurate location.</li>
            <li>Avoid unnecessary personal information.</li>
          </ul>

          <div className="guidance-note">
            Your complaint will receive a unique reference
            number and be assigned to the appropriate
            municipal department by the backend.
          </div>

          <p className="muted-text">
            CivicAI is an academic demonstration, not an
            emergency reporting service.
          </p>
        </aside>
      </div>
    </section>
  )
}