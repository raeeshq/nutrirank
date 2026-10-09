import * as React from "react"
import { cn } from "cn"

import { ChatMessage } from "@/components/chat/chat-message"
import type { ChatStatus, Message } from "@/hooks/use-chat"

// How close to the bottom (in px) still counts as "following" the answer
const STICK_THRESHOLD = 80

export function ChatMessages({
  messages,
  status,
  className,
}: {
  messages: Message[]
  status: ChatStatus
  className?: string
}) {
  const scrollRef = React.useRef<HTMLDivElement>(null)
  const stickToBottomRef = React.useRef(true)
  const messageCountRef = React.useRef(0)

  function handleScroll() {
    const element = scrollRef.current
    if (!element) {
      return
    }
    stickToBottomRef.current =
      element.scrollHeight - element.scrollTop - element.clientHeight <
      STICK_THRESHOLD
  }

  // Follow the answer as it streams, unless the user scrolled up to read.
  // Sending a new question always jumps back to the bottom.
  React.useEffect(() => {
    if (messages.length > messageCountRef.current) {
      stickToBottomRef.current = true
    }
    messageCountRef.current = messages.length

    const element = scrollRef.current
    if (element && stickToBottomRef.current) {
      element.scrollTop = element.scrollHeight
    }
  }, [messages])

  return (
    <div
      ref={scrollRef}
      onScroll={handleScroll}
      className={cn("overflow-y-auto", className)}
    >
      <div className="mx-auto flex w-full max-w-2xl flex-col gap-8 px-4 py-8">
        {messages.map((message, index) => (
          <ChatMessage
            key={message.id}
            message={message}
            isStreaming={
              status === "streaming" && index === messages.length - 1
            }
          />
        ))}
      </div>
    </div>
  )
}
