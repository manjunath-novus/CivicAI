import {
  useEffect,
  useRef,
  useState,
} from 'react'

import type {
  FormEvent,
} from 'react'

import {
  Bot,
  BookOpen,
  Send,
  RotateCcw,
  Square,
  MessageSquare,
  ShieldCheck,
  LoaderCircle,
} from 'lucide-react'

import {
  Link,
} from 'react-router-dom'

import AssistantAnswer from
  '../components/assistant/AssistantAnswer'

import {
  assistantService,
} from '../services/assistantService'

import {
  MAX_QUESTION_LENGTH,
  MAX_LOCAL_EXCHANGES,
  SUGGESTED_QUESTIONS,
  validateAssistantQuestion,
} from '../types/assistant'

import type {
  AssistantExchange,
} from '../types/assistant'

export default function AssistantPage() {
  const [question, setQuestion] =
    useState('')

  const [exchanges, setExchanges] =
    useState<AssistantExchange[]>([])

  const [pendingQuestion, setPendingQuestion] =
    useState('')

  const [loading, setLoading] =
    useState(false)

  const [error, setError] =
    useState('')

  const [notice, setNotice] =
    useState('')

  const requestRef =
    useRef<AbortController | null>(null)

  const exchangeIdRef =
    useRef(0)

  useEffect(() => {
    return () => {
      requestRef.current?.abort()
      requestRef.current = null
    }
  }, [])

  async function askQuestion() {
    if (requestRef.current) {
      return
    }

    const submittedQuestion =
      question.trim()

    const validationError =
      validateAssistantQuestion(
        submittedQuestion,
      )

    if (validationError) {
      setError(validationError)
      return
    }

    const controller =
      new AbortController()

    requestRef.current = controller

    setLoading(true)
    setError('')
    setNotice('')
    setPendingQuestion(submittedQuestion)

    try {
      const response =
        await assistantService.ask(
          submittedQuestion,
          controller.signal,
        )

      if (
        controller.signal.aborted ||
        requestRef.current !== controller
      ) {
        return
      }

      exchangeIdRef.current += 1

      const exchange: AssistantExchange = {
        id: exchangeIdRef.current,
        question: submittedQuestion,
        response,
      }

      setExchanges((previous) => [
        ...previous,
        exchange,
      ].slice(-MAX_LOCAL_EXCHANGES))

      setQuestion('')

    } catch (err) {
      if (
        !controller.signal.aborted &&
        requestRef.current === controller
      ) {
        setError(
          err instanceof Error
            ? err.message
            : 'Unable to contact the assistant.',
        )
      }

    } finally {
      if (
        requestRef.current === controller
      ) {
        requestRef.current = null

        setLoading(false)
        setPendingQuestion('')
      }
    }
  }

  function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    void askQuestion()
  }

  function selectSuggestion(
    suggestion: string,
  ) {
    if (requestRef.current) return

    setQuestion(suggestion)
    setError('')
    setNotice('')
  }

  function cancelRequest() {
    const controller =
      requestRef.current

    if (!controller) {
      return
    }

    requestRef.current = null

    controller.abort()

    setLoading(false)
    setPendingQuestion('')
    setError('')

    setNotice(
      'Request cancelled locally. You can edit or resubmit your question.',
    )
  }

  function clearConversation() {
    const controller =
      requestRef.current

    requestRef.current = null

    controller?.abort()

    setExchanges([])
    setQuestion('')
    setPendingQuestion('')
    setLoading(false)
    setError('')
    setNotice('')
  }

  const canSubmit =
    !loading &&
    question.trim().length >= 3 &&
    question.trim().length <=
      MAX_QUESTION_LENGTH

  return (
    <main className="assistant-page">
      <header className="assistant-page-header">
        <div className="assistant-page-icon">
          <Bot size={34} />
        </div>

        <div className="assistant-page-intro">
          <h1>Municipal AI Assistant</h1>

          <p>
            Ask questions about municipal services,
            complaint procedures and CivicAI features.
          </p>
        </div>

        <button
          type="button"
          className="button button-outline"
          onClick={clearConversation}
        >
          <RotateCcw size={17} />
          Clear Conversation
        </button>
      </header>

      <section
        className="assistant-privacy-banner"
        aria-label="Assistant privacy notice"
      >
        <ShieldCheck size={22} />

        <div>
          <strong>
            General municipal guidance only
          </strong>

          <p>
            Do not enter passwords, identity numbers,
            private addresses or confidential
            complaint information.
          </p>

          <p>
            Questions may be sent to a configured
            external AI provider. This assistant
            cannot access or modify your private
            complaints.
          </p>
        </div>
      </section>

      <section className="assistant-workspace">
        {exchanges.length === 0 &&
          !loading && (
            <div className="assistant-welcome">
              <BookOpen size={42} />

              <h2>
                How can we help you?
              </h2>

              <p>
                Explore the CivicAI municipal
                knowledge base using everyday
                language.
              </p>

              <div className="assistant-suggestions">
                {SUGGESTED_QUESTIONS.map(
                  (suggestion) => (
                    <button
                      key={suggestion}
                      type="button"
                      className="assistant-suggestion"
                      onClick={() =>
                        selectSuggestion(
                          suggestion,
                        )
                      }
                    >
                      <MessageSquare size={17} />

                      <span>{suggestion}</span>
                    </button>
                  ),
                )}
              </div>
            </div>
          )}

        <div
          className="assistant-conversation"
          aria-label="Assistant conversation"
        >
          {exchanges.map((exchange) => (
            <div
              key={exchange.id}
              className="assistant-exchange"
            >
              <div className="assistant-question-row">
                <div className="assistant-question">
                  <small>You</small>

                  <p>{exchange.question}</p>
                </div>
              </div>

              <AssistantAnswer
                response={exchange.response}
              />
            </div>
          ))}

          {loading && (
            <div className="assistant-exchange">
              <div className="assistant-question-row">
                <div className="assistant-question">
                  <small>You</small>

                  <p>{pendingQuestion}</p>
                </div>
              </div>

              <div
                className="assistant-loading"
                role="status"
              >
                <LoaderCircle
                  className="assistant-spinner"
                  size={22}
                />

                <div>
                  <strong>
                    Searching municipal knowledge...
                  </strong>

                  <p>
                    Retrieving relevant information
                    and preparing a response.
                  </p>
                </div>
              </div>
            </div>
          )}
        </div>

        {error && (
          <div
            className="assistant-error"
            role="alert"
          >
            <strong>
              Unable to complete your request
            </strong>

            <p>{error}</p>

            <small>
              Your question has been retained.
              Review it before submitting again.
            </small>
          </div>
        )}

        {notice && (
          <p
            className="assistant-request-notice"
            role="status"
          >
            {notice}
          </p>
        )}

        <form
          className="assistant-question-form"
          onSubmit={handleSubmit}
        >
          <label htmlFor="assistant-question">
            Your Question
          </label>

          <textarea
            id="assistant-question"
            value={question}
            rows={4}
            maxLength={MAX_QUESTION_LENGTH}
            disabled={loading}
            placeholder="Ask about municipal services..."
            onChange={(event) => {
              setQuestion(event.target.value)
              setError('')
              setNotice('')
            }}
          />

          <div className="assistant-form-footer">
            <small>
              {question.length} /
              {' '}
              {MAX_QUESTION_LENGTH} characters
            </small>

            {loading ? (
              <button
                type="button"
                className="button button-outline"
                onClick={cancelRequest}
              >
                <Square size={16} />
                Cancel Request
              </button>
            ) : (
              <button
                type="submit"
                className="button button-primary"
                disabled={!canSubmit}
              >
                <Send size={17} />

                {error
                  ? 'Retry Question'
                  : 'Ask Assistant'}
              </button>
            )}
          </div>
        </form>

        <p className="assistant-session-note">
          Each question is processed independently.
          Up to {MAX_LOCAL_EXCHANGES} completed
          exchanges are kept on this page.
          History is cleared when you leave or
          reload the page.
        </p>
      </section>

      <section className="assistant-chatbot-link">
        <MessageSquare size={24} />

        <div>
          <h3>
            Need to register or track a complaint?
          </h3>

          <p>
            Use the existing grievance chatbot
            for complaint-specific actions.
          </p>
        </div>

        <Link
          to="/chatbot"
          className="button button-outline"
        >
          Open Grievance Chatbot
        </Link>
      </section>
    </main>
  )
}