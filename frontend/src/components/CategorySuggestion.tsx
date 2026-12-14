import { useRef, useState } from 'react'

import {
  Sparkles,
  CheckCircle,
} from 'lucide-react'

import {
  chatbotService,
} from '../services/chatbotService'

import {
  CATEGORY_LABELS,
} from '../types/complaint'

import type {
  ComplaintCategory,
} from '../types/complaint'

import type {
  PredictionResponse,
} from '../types/chatbot'

interface Props {
  description: string
  onAccept: (category: ComplaintCategory) => void
}

export default function CategorySuggestion({
  description,
  onAccept,
}: Props) {
  const [prediction, setPrediction] =
    useState<PredictionResponse | null>(null)

  const [predictedText, setPredictedText] =
    useState('')

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [accepted, setAccepted] = useState(false)

  const requestInProgress = useRef(false)

  const text = description.trim()

  const currentPrediction =
    predictedText === text ? prediction : null

  async function suggestCategory() {
    if (
      text.length < 3 ||
      text.length > 5000 ||
      requestInProgress.current
    ) {
      return
    }

    requestInProgress.current = true

    setLoading(true)
    setError('')
    setPrediction(null)
    setAccepted(false)
    setPredictedText(text)

    try {
      const result =
        await chatbotService.predictCategory(text)

      setPrediction(result)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to suggest a category.',
      )
    } finally {
      requestInProgress.current = false
      setLoading(false)
    }
  }

  function acceptSuggestion() {
    if (!currentPrediction?.category) return

    onAccept(currentPrediction.category)
    setAccepted(true)
  }

  return (
    <div className="prediction-panel">
      <div className="prediction-heading">
        <Sparkles size={20} />

        <strong>Intelligent Category Suggestion</strong>
      </div>

      <p className="muted-text">
        Describe your issue to receive a category
        suggestion. You remain responsible for
        selecting the correct category.
      </p>

      <button
        type="button"
        className="button button-outline"
        disabled={
          loading ||
          text.length < 3 ||
          text.length > 5000
        }
        onClick={suggestCategory}
      >
        <Sparkles size={16} />

        {loading
          ? 'Analyzing description...'
          : 'Suggest Category'}
      </button>

      {error && (
        <p className="prediction-error" role="alert">
          {error}
        </p>
      )}

      {currentPrediction && (
        <div className="prediction-result">
          {currentPrediction.category ? (
            <>
              <small>
                {currentPrediction.source === 'rule'
                  ? 'Rule-based suggestion'
                  : 'Machine learning suggestion'}
              </small>

              <strong>
                {CATEGORY_LABELS[currentPrediction.category]}
              </strong>

              {currentPrediction.confidence !== null && (
                <p className="muted-text">
                  Model score:{' '}
                  {(
                    currentPrediction.confidence * 100
                  ).toFixed(1)}%
                  {' '}(not calibrated)
                </p>
              )}

              <button
                type="button"
                className="button button-primary"
                onClick={acceptSuggestion}
              >
                <CheckCircle size={16} />

                {accepted
                  ? 'Use Suggested Category Again'
                  : 'Use Suggested Category'}
              </button>

              {accepted && (
                <small role="status">
                  Suggestion applied to the category field.
                </small>
              )}
            </>
          ) : (
            <p>
              Unable to determine a reliable category.
              Please select one manually.
            </p>
          )}
        </div>
      )}
    </div>
  )
}