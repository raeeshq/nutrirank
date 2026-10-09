import { EventSourceParserStream } from "eventsource-parser/stream"

import { supabase } from "@/lib/supabase"

const SESSION_EXPIRED_MESSAGE = "Your session expired. Please sign in again."
const ERROR_MESSAGE = "Something went wrong. Please try again."

export type Conversation = {
  id: string
  title: string
  updated_at: string
}

export type SavedMessage = {
  id: number
  role: "user" | "assistant"
  content: string
}

// The conversation doesn't exist, or belongs to someone else
export class NotFoundError extends Error {}

/**
 * Call the backend as the signed-in user, throwing unless the response is OK.
 */
async function apiFetch(path: string, init: RequestInit = {}) {
  // getSession refreshes the access token first if it has expired
  const { data } = await supabase.auth.getSession()
  if (!data.session) {
    throw new Error(SESSION_EXPIRED_MESSAGE)
  }

  const headers = new Headers(init.headers)
  headers.set("Authorization", `Bearer ${data.session.access_token}`)
  const response = await fetch(`${import.meta.env.VITE_API_URL}${path}`, {
    ...init,
    headers,
  })

  if (response.status === 401) {
    throw new Error(SESSION_EXPIRED_MESSAGE)
  }
  if (response.status === 404) {
    throw new NotFoundError("This chat no longer exists.")
  }
  if (!response.ok) {
    throw new Error(ERROR_MESSAGE)
  }
  return response
}

/** List the user's conversations, most recently active first. */
export async function listConversations(): Promise<Conversation[]> {
  const response = await apiFetch("/chats")
  return response.json()
}

/** List a conversation's saved messages, oldest first. */
export async function listMessages(
  conversationId: string,
  signal?: AbortSignal
): Promise<SavedMessage[]> {
  const response = await apiFetch(`/chats/${conversationId}/messages`, {
    signal,
  })
  return response.json()
}

/** Delete a conversation and its messages. */
export async function deleteConversation(conversationId: string) {
  await apiFetch(`/chats/${conversationId}`, { method: "DELETE" })
}

type StreamChatOptions = {
  // The conversation was started here and may not be saved yet, so it may be created
  newChat: boolean
  signal?: AbortSignal
  onToken: (text: string) => void
  onRefusal: (text: string) => void
}

/**
 * Ask a question in a conversation and stream its answer.
 *
 * The backend answers with the conversation's earlier messages as context, creates a
 * `newChat` conversation on its first question, and saves both messages once the answer is
 * complete. A conversation that isn't new and doesn't exist (e.g. it was deleted) is a 404.
 * It sends Server-Sent Events whose `data` is always JSON: `token` events carry text
 * chunks, a `refusal` event carries text that replaces the answer so far, and an `error`
 * event ends the stream.
 */
export async function streamChat(
  conversationId: string,
  query: string,
  { newChat, signal, onToken, onRefusal }: StreamChatOptions
) {
  const response = await apiFetch(`/chats/${conversationId}/messages`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, new_chat: newChat }),
    signal,
  })
  if (!response.body) {
    throw new Error(ERROR_MESSAGE)
  }

  const reader = response.body
    .pipeThrough(new TextDecoderStream())
    .pipeThrough(new EventSourceParserStream())
    .getReader()

  while (true) {
    const { done, value: event } = await reader.read()
    if (done) {
      return
    }

    switch (event.event) {
      case "token":
        onToken(JSON.parse(event.data))
        break
      case "refusal":
        onRefusal(JSON.parse(event.data))
        break
      case "error":
        throw new Error(JSON.parse(event.data))
    }
  }
}
