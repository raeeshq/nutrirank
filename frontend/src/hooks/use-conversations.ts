import * as React from "react"

import {
  deleteConversation,
  listConversations,
  NotFoundError,
  type Conversation,
} from "@/lib/api"

/**
 * Hold the signed-in user's conversations for the sidebar, most recently active first.
 */
export function useConversations() {
  // undefined while loading, null if loading failed
  const [conversations, setConversations] = React.useState<
    Conversation[] | null
  >()
  // Counts refreshes so a slow, older response can't overwrite a newer one
  const latestRefreshRef = React.useRef(0)

  const refresh = React.useCallback(async () => {
    const refreshId = ++latestRefreshRef.current
    let next: Conversation[] | null
    try {
      next = await listConversations()
    } catch {
      next = null
    }
    if (refreshId === latestRefreshRef.current) {
      setConversations(next)
    }
  }, [])

  React.useEffect(() => {
    refresh()
  }, [refresh])

  /** Move a conversation to the top, adding it with `title` if it isn't listed yet. */
  const touch = React.useCallback((id: string, title: string) => {
    setConversations((current) => {
      if (!current) {
        return current
      }
      const conversation = current.find((item) => item.id === id) ?? {
        id,
        title,
      }
      return [
        { ...conversation, updated_at: new Date().toISOString() },
        ...current.filter((item) => item.id !== id),
      ]
    })
  }, [])

  const remove = React.useCallback(async (id: string) => {
    try {
      await deleteConversation(id)
    } catch (error) {
      // Already gone, e.g. deleted in another tab or never saved
      if (!(error instanceof NotFoundError)) {
        throw error
      }
    }
    setConversations((current) => current?.filter((item) => item.id !== id))
  }, [])

  return { conversations, refresh, touch, remove }
}
