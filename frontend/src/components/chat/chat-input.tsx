import * as React from "react"
import { ArrowUpIcon, SquareIcon, SquarePenIcon } from "lucide-react"
import { cn } from "cn"

import { Button } from "@/components/ui/button"
import type { ChatStatus } from "@/hooks/use-chat"

// The backend rejects longer questions
const MAX_QUERY_LENGTH = 1000

export function ChatInput({
  status,
  onSend,
  onStop,
  onNewChat,
  className,
}: {
  status: ChatStatus
  onSend: (text: string) => void
  onStop: () => void
  // Leave out while the chat is empty: there is nothing to clear, so the button is disabled
  onNewChat?: () => void
  className?: string
}) {
  const [value, setValue] = React.useState("")
  const textareaRef = React.useRef<HTMLTextAreaElement>(null)

  const isStreaming = status === "streaming"
  // Also wait while a saved chat loads, so the question lands after its messages
  const canSend = value.trim().length > 0 && status === "idle"

  React.useEffect(() => {
    textareaRef.current?.focus()
  }, [])

  function submit() {
    if (!canSend) {
      return
    }
    onSend(value)
    setValue("")
    textareaRef.current?.focus()
  }

  function handleKeyDown(event: React.KeyboardEvent<HTMLTextAreaElement>) {
    // Shift+Enter adds a new line; Enter while composing (e.g. Japanese input) confirms the text
    if (
      event.key === "Enter" &&
      !event.shiftKey &&
      !event.nativeEvent.isComposing
    ) {
      event.preventDefault()
      submit()
    }
  }

  return (
    <form
      className={cn(
        "flex w-full cursor-text flex-col gap-2 rounded-3xl border bg-card p-4 shadow-[0_24px_32px_-24px_rgb(0_0_0/0.35)]",
        className
      )}
      onClick={() => textareaRef.current?.focus()}
      onSubmit={(event) => {
        event.preventDefault()
        submit()
      }}
    >
      {/* Grows with its content; the height cap stops long messages from filling the screen */}
      <textarea
        ref={textareaRef}
        value={value}
        onChange={(event) => setValue(event.target.value)}
        onKeyDown={handleKeyDown}
        maxLength={MAX_QUERY_LENGTH}
        rows={1}
        placeholder="Message..."
        aria-label="Message"
        className="field-sizing-content max-h-52 min-h-11 w-full resize-none bg-transparent px-2 pt-1 text-base text-foreground outline-none placeholder:text-muted-foreground"
      />
      <div className="flex justify-between">
        {/* The icon lines up with the message text. The ghost hover (muted/50) matches the dark card, so tint with the foreground instead */}
        <Button
          type="button"
          variant="ghost"
          size="lg"
          disabled={!onNewChat}
          onClick={onNewChat}
          className="rounded-full text-muted-foreground dark:hover:bg-foreground/6 [&_svg]:text-icon"
        >
          <SquarePenIcon data-icon="inline-start" />
          New chat
        </Button>
        {isStreaming ? (
          <Button
            type="button"
            size="icon-lg"
            onClick={onStop}
            aria-label="Stop answering"
            className="rounded-full"
          >
            <SquareIcon className="size-3 fill-current" />
          </Button>
        ) : (
          <Button
            type="submit"
            size="icon-lg"
            disabled={!canSend}
            aria-label="Send message"
            className="rounded-full disabled:bg-foreground/10 disabled:text-muted-foreground disabled:opacity-100"
          >
            <ArrowUpIcon className="size-4.5" />
          </Button>
        )}
      </div>
    </form>
  )
}
