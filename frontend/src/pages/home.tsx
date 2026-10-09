import { useEffect } from "react"
import { AlertCircleIcon } from "lucide-react"

import { AppSidebar } from "@/components/app-sidebar"
import { ChatInput } from "@/components/chat/chat-input"
import { preloadMarkdown } from "@/components/chat/chat-message"
import { ChatMessages } from "@/components/chat/chat-messages"
import { ChatWelcome } from "@/components/chat/chat-welcome"
import { ThemeToggle } from "@/components/theme-toggle"
import {
  SidebarInset,
  SidebarProvider,
  SidebarTrigger,
} from "@/components/ui/sidebar"
import { TooltipProvider } from "@/components/ui/tooltip"
import { useChat } from "@/hooks/use-chat"
import { useConversations } from "@/hooks/use-conversations"

export function HomePage() {
  const { conversationId, messages, status, error, send, stop, open, reset } =
    useChat()
  const { conversations, refresh, touch, remove } = useConversations()
  const isEmpty = messages.length === 0 && status === "idle" && !error

  // Fetch the Markdown renderer now, so it's ready before the first answer arrives
  useEffect(() => {
    preloadMarkdown()
  }, [])

  async function handleSend(text: string) {
    // Show the chat at the top of the sidebar straight away
    touch(conversationId, text.trim())
    await send(text)
    // The saved list is the source of truth: a chat whose first answer was stopped drops out
    refresh()
  }

  async function handleSelect(id: string) {
    if (id === conversationId && !error) {
      return
    }
    // It may have been deleted elsewhere, so bring the list up to date
    if (!(await open(id))) {
      refresh()
    }
  }

  async function handleDelete(id: string) {
    await remove(id)
    if (id === conversationId) {
      reset()
    }
  }

  const input = (
    <ChatInput
      status={status}
      onSend={handleSend}
      onStop={stop}
      onNewChat={isEmpty ? undefined : reset}
    />
  )

  return (
    <TooltipProvider>
      <SidebarProvider>
        <AppSidebar
          conversations={conversations}
          activeId={conversationId}
          onSelect={handleSelect}
          onDelete={handleDelete}
          onNewChat={reset}
        />
        {/* A fixed height keeps the header and composer in place while only the messages scroll */}
        <SidebarInset className="h-svh min-w-0">
          <header className="flex h-14 shrink-0 items-center justify-between px-3">
            <SidebarTrigger className="text-icon hover:text-foreground" />
            <ThemeToggle className="mr-1" />
          </header>
          {isEmpty ? (
            // The bottom padding roughly offsets the header so the prompt sits at the centre of the screen
            <div className="flex flex-1 flex-col items-center justify-center gap-10 px-4 pb-12">
              <ChatWelcome />
              <div className="w-full max-w-2xl">{input}</div>
            </div>
          ) : (
            <>
              {error ? (
                <div className="mx-auto flex w-full max-w-2xl flex-1 items-start gap-2 px-4 py-8 text-sm text-destructive">
                  <AlertCircleIcon className="size-4 shrink-0 translate-y-0.5" />
                  {error}
                </div>
              ) : (
                <ChatMessages
                  messages={messages}
                  status={status}
                  className="min-h-0 flex-1"
                />
              )}
              <div className="mx-auto w-full max-w-2xl px-4 pb-4">{input}</div>
            </>
          )}
        </SidebarInset>
      </SidebarProvider>
    </TooltipProvider>
  )
}
