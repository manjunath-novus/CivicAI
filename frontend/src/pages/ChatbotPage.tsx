import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'

import { Link } from 'react-router-dom'

import {
  Bot,
  UserRound,
  Send,
  Plus,
  RefreshCw,
  MessageCircle,
  CheckCircle,
} from 'lucide-react'

import {
  chatbotService,
} from '../services/chatbotService'

import {
  CATEGORY_LABELS,
} from '../types/complaint'

import type {
  Conversation,
  ChatResponse,
} from '../types/chatbot'

interface DisplayMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
}

const QUICK_ACTIONS = [
  'Register a complaint',
  'Track my complaint',
  'Help',
]

export default function ChatbotPage() {
  const [conversation, setConversation] =
    useState<Conversation | null>(null)

  const [messages, setMessages] =
    useState<DisplayMessage[]>([])

  const [lastResponse, setLastResponse] =
    useState<ChatResponse | null>(null)

  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [needsRefresh, setNeedsRefresh] =
    useState(false)

  const requestInProgress = useRef(false)

  const messageEndRef =
    useRef<HTMLDivElement>(null)

  useEffect(() => {
    messageEndRef.current?.scrollIntoView?.({
      block: 'end',
    })
  }, [messages, busy])

  const terminal =
    conversation?.state === 'completed' ||
    conversation?.state === 'cancelled'

  async function loadHistory(sessionId: string) {
    const history =
      await chatbotService.getHistory(sessionId)

    setMessages(
      history.messages.map((message) => ({
        id: String(message.id),
        role: message.role,
        content: message.content,
      })),
    )
  }

  async function startConversation() {
    if (requestInProgress.current) return

    requestInProgress.current = true

    setBusy(true)
    setError('')
    setMessages([])
    setConversation(null)
    setLastResponse(null)
    setInput('')
    setNeedsRefresh(false)

    try {
      const result =
        await chatbotService.startConversation()

      setConversation(result)

      try {
        await loadHistory(result.session_id)
      } catch {
        setNeedsRefresh(true)

        setError(
          'Conversation started, but history could not be loaded.',
        )
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to start conversation.',
      )
    } finally {
      requestInProgress.current = false
      setBusy(false)
    }
  }

  async function refreshConversation() {
    if (!conversation || requestInProgress.current) {
      return
    }

    requestInProgress.current = true

    setBusy(true)
    setError('')

    try {
      const result =
        await chatbotService.getConversation(
          conversation.session_id,
        )

      await loadHistory(result.session_id)

      setConversation(result)
      setLastResponse(null)
      setNeedsRefresh(false)
    } catch {
      setError('Unable to synchronize conversation.')
    } finally {
      requestInProgress.current = false
      setBusy(false)
    }
  }

  async function sendMessage(text: string) {
    const message = text.trim()

    if (
      !conversation ||
      terminal ||
      needsRefresh ||
      requestInProgress.current ||
      !message ||
      message.length > 2000
    ) {
      return
    }

    requestInProgress.current = true

    setBusy(true)
    setError('')
    setInput('')

    try {
      const response =
        await chatbotService.sendMessage(
          conversation.session_id,
          message,
        )

      setConversation({
        ...conversation,
        state: response.state,
        intent: response.intent,
        collected_data: response.collected_data,
        complaint_id: response.complaint_id,
      })

      setLastResponse(response)

      setMessages((previous) => [
        ...previous,
        {
          id: crypto.randomUUID(),
          role: 'user',
          content: message,
        },
        {
          id: crypto.randomUUID(),
          role: 'assistant',
          content: response.reply,
        },
      ])
    } catch (err) {
      setInput(message)
      setNeedsRefresh(true)

      setError(
        `${err instanceof Error ? err.message : 'Message failed.'} ` +
        'Refresh the conversation before sending again.',
      )
    } finally {
      requestInProgress.current = false
      setBusy(false)
    }
  }

  function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    void sendMessage(input)
  }

  const collected = conversation?.collected_data

  return (
    <section className="container dashboard-page">
      <div className="page-heading">
        <div>
          <span className="eyebrow">
            INTELLIGENT CIVIC SERVICES
          </span>

          <h1>AI Assistant</h1>

          <p className="muted-text">
            Register and track municipal complaints
            through a guided conversation.
          </p>
        </div>

        <button
          className="button button-primary"
          onClick={startConversation}
          disabled={busy}
        >
          <Plus size={18} />
          New Conversation
        </button>
      </div>

      <div className="chat-layout">
        <div className="chat-panel">
          <header className="chat-header">
            <div className="chat-avatar">
              <Bot size={26} />
            </div>

            <div>
              <strong>CivicAI Assistant</strong>

              <small>
                Guided grievance assistance
              </small>
            </div>
          </header>

          <div
            className="chat-messages"
            role="log"
            aria-label="Conversation messages"
            aria-live="polite"
          >
            {!conversation && !busy && (
              <div className="chat-welcome">
                <div className="feature-icon">
                  <MessageCircle size={30} />
                </div>

                <h2>How can I help you?</h2>

                <p>
                  Start a conversation to register
                  or track a municipal complaint.
                </p>

                <button
                  className="button button-primary"
                  onClick={startConversation}
                >
                  Start Conversation
                </button>
              </div>
            )}

            {messages.map((message) => (
              <div
                key={message.id}
                className={`chat-message chat-${message.role}`}
              >
                <div className="message-avatar">
                  {message.role === 'assistant'
                    ? <Bot size={19} />
                    : <UserRound size={19} />}
                </div>

                <div className="message-bubble">
                  <small>
                    {message.role === 'assistant'
                      ? 'CivicAI'
                      : 'You'}
                  </small>

                  <p>{message.content}</p>
                </div>
              </div>
            ))}

            {busy && (
              <p className="chat-loading" role="status">
                Please wait...
              </p>
            )}

            <div ref={messageEndRef} />
          </div>

          {error && (
            <div className="chat-error">
              <p role="alert">{error}</p>

              {needsRefresh && (
                <button
                  className="button button-outline"
                  disabled={busy}
                  onClick={refreshConversation}
                >
                  <RefreshCw size={16} />
                  Refresh Conversation
                </button>
              )}
            </div>
          )}

          {conversation?.state === 'active' &&
            !needsRefresh && (
              <div className="chat-quick-actions">
                {QUICK_ACTIONS.map((action) => (
                  <button
                    key={action}
                    className="quick-action"
                    disabled={busy}
                    onClick={() => sendMessage(action)}
                  >
                    {action}
                  </button>
                ))}
              </div>
            )}

          {conversation?.state === 'confirming' &&
            !needsRefresh && (
              <div className="chat-confirmation">
                <p>Confirm your complaint submission.</p>

                <div>
                  <button
                    className="button button-primary"
                    disabled={busy}
                    onClick={() => sendMessage('yes')}
                  >
                    Confirm Complaint
                  </button>

                  <button
                    className="button button-outline"
                    disabled={busy}
                    onClick={() => sendMessage('no')}
                  >
                    Cancel
                  </button>
                </div>
              </div>
            )}

          {terminal && (
            <div className="chat-terminal">
              <CheckCircle size={20} />

              <div>
                <strong>
                  {conversation.state === 'completed'
                    ? 'Conversation completed'
                    : 'Conversation cancelled'}
                </strong>

                {lastResponse?.reference_id && (
                  <p>{lastResponse.reference_id}</p>
                )}

                {conversation.complaint_id && (
                  <Link
                    to={`/complaints/${conversation.complaint_id}`}
                    className="chat-result-link"
                  >
                    View Complaint
                  </Link>
                )}
              </div>
            </div>
          )}

          <form
            className="chat-input-area"
            onSubmit={handleSubmit}
          >
            <input
              aria-label="Chat message"
              placeholder="Type your message..."
              value={input}
              onChange={(event) =>
                setInput(event.target.value)
              }
              maxLength={2000}
              disabled={
                !conversation ||
                terminal ||
                busy ||
                needsRefresh
              }
            />

            <button
              type="submit"
              className="button button-primary"
              aria-label="Send message"
              disabled={
                !conversation ||
                terminal ||
                busy ||
                needsRefresh ||
                !input.trim()
              }
            >
              <Send size={19} />
            </button>
          </form>
        </div>

        <aside className="chat-sidebar">
          <div className="content-card">
            <h2>Conversation Details</h2>

            <dl className="chat-details">
              <dt>State</dt>
              <dd>
                {conversation?.state ?? 'Not started'}
              </dd>

              <dt>Intent</dt>
              <dd>
                {conversation?.intent.replaceAll('_', ' ') ??
                  'Not detected'}
              </dd>

              <dt>Category</dt>
              <dd>
                {collected?.category
                  ? CATEGORY_LABELS[collected.category]
                  : 'Not selected'}
              </dd>

              <dt>Title</dt>
              <dd>{collected?.title ?? 'Not provided'}</dd>

              <dt>Description</dt>
              <dd>
                {collected?.description ?? 'Not provided'}
              </dd>

              <dt>Location</dt>
              <dd>
                {collected?.address ?? 'Not provided'}
              </dd>
            </dl>
          </div>

          <div className="content-card">
            <h2>How to use</h2>

            <ul className="chat-help-list">
              <li>Describe your municipal problem.</li>
              <li>Answer the assistant's questions.</li>
              <li>Review and confirm your complaint.</li>
              <li>Use your reference number for tracking.</li>
              <li>Type "cancel" to end a conversation.</li>
            </ul>

            <p className="muted-text">
              AI suggestions may be inaccurate.
              Always review complaint information.
            </p>
          </div>
        </aside>
      </div>
    </section>
  )
}