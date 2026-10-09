import * as React from "react"

import { listMessages, streamChat } from "@/lib/api"

export type Message = {
  id: string
  role: "user" | "assistant"
  content: string
  error?: string
}

export type ChatStatus = "idle" | "loading" | "streaming"

const ERROR_MESSAGE = "Something went wrong. Please try again."

function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : ERROR_MESSAGE
}

/**
 * Hold the open conversation: load a saved one, or stream answers into it.
 *
 * Questions are sent with the conversation's id, and the backend adds the earlier
 * messages as context. Only complete answers are saved, so a stopped answer stays on
 * screen but is gone once the conversation is loaded again.
 */
export function useChat() {
  // A new chat picks its id up front; the backend creates it with the first question
  const [conversationId, setConversationId] = React.useState<string>(() =>
    crypto.randomUUID()
  )
  // Whether the conversation was started here and may not be saved yet
  const isNewRef = React.useRef(true)
  const [messages, setMessages] = React.useState<Message[]>([])
  const [status, setStatus] = React.useState<ChatStatus>("idle")
  // Why the conversation couldn't be loaded
  const [error, setError] = React.useState<string | null>(null)
  const controllerRef = React.useRef<AbortController | null>(null)

  // Mark a request as finished, unless a newer one (e.g. opening another chat) replaced it
  const finish = React.useCallback((controller: AbortController) => {
    if (controllerRef.current === controller) {
      controllerRef.current = null
      setStatus("idle")
    }
  }, [])

  const send = React.useCallback(
    async (text: string) => {
      const query = text.trim()
      if (!query || controllerRef.current) {
        return
      }

      const controller = new AbortController()
      controllerRef.current = controller
      const answerId = crypto.randomUUID()

      const updateAnswer = (update: (message: Message) => Message) => {
        setMessages((current) =>
          current.map((message) =>
            message.id === answerId ? update(message) : message
          )
        )
      }

      setMessages((current) => [
        ...current,
        { id: crypto.randomUUID(), role: "user", content: query },
        { id: answerId, role: "assistant", content: "" },
      ])
      setStatus("streaming")

      try {
        await streamChat(conversationId, query, {
          newChat: isNewRef.current,
          signal: controller.signal,
          onToken: (token) =>
            updateAnswer((message) => ({
              ...message,
              content: message.content + token,
            })),
          // A refused answer is incomplete, so it is replaced rather than kept
          onRefusal: (text) =>
            updateAnswer((message) => ({ ...message, content: text })),
        })
        // A complete answer is saved, so the conversation now exists
        isNewRef.current = false
      } catch (error) {
        // Stopping keeps whatever was streamed so far
        if (!controller.signal.aborted) {
          updateAnswer((message) => ({
            ...message,
            error: errorMessage(error),
          }))
        }
      } finally {
        finish(controller)
      }
    },
    [conversationId, finish]
  )

  /** Show a saved conversation. Resolves to false if it couldn't be loaded. */
  const open = React.useCallback(
    async (id: string) => {
      controllerRef.current?.abort()
      const controller = new AbortController()
      controllerRef.current = controller
      isNewRef.current = false
      setConversationId(id)
      setMessages([])
      setError(null)
      setStatus("loading")

      try {
        const saved = await listMessages(id, controller.signal)
        setMessages(
          saved.map(({ id, role, content }) => ({
            id: String(id),
            role,
            content,
          }))
        )
        return true
      } catch (error) {
        if (controller.signal.aborted) {
          return true
        }
        setError(errorMessage(error))
        return false
      } finally {
        finish(controller)
      }
    },
    [finish]
  )

  const stop = React.useCallback(() => {
    controllerRef.current?.abort()
  }, [])

  const reset = React.useCallback(() => {
    controllerRef.current?.abort()
    controllerRef.current = null
    isNewRef.current = true
    setConversationId(crypto.randomUUID())
    setMessages([])
    setError(null)
    setStatus("idle")
  }, [])

  return { conversationId, messages, status, error, send, stop, open, reset }
}
