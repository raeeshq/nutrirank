import { lazy, Suspense } from "react"
import { AlertCircleIcon } from "lucide-react"
import remend from "remend"

import { CopyButton } from "@/components/chat/copy-button"
import type { Message } from "@/hooks/use-chat"

// The Markdown renderer is a large share of the app's code, and the login screen
// doesn't need it, so it loads on its own once the user is signed in
export const preloadMarkdown = () => import("@/components/chat/markdown")
const Markdown = lazy(preloadMarkdown)

export function ChatMessage({
  message,
  isStreaming,
}: {
  message: Message
  isStreaming: boolean
}) {
  if (message.role === "user") {
    return (
      <div className="group flex flex-col items-end gap-1">
        <div className="w-fit max-w-[80%] rounded-3xl bg-muted px-5 py-2.5 wrap-anywhere whitespace-pre-wrap">
          {message.content}
        </div>
        {/* Shown on hover with a mouse; touch screens have no hover, so it stays visible there */}
        <CopyButton
          text={message.content}
          className="focus-visible:opacity-100 data-popup-open:opacity-100 pointer-fine:opacity-0 pointer-fine:group-hover:opacity-100"
        />
      </div>
    )
  }

  // While streaming, close unfinished syntax such as `**bold`, so it doesn't flash as
  // raw text. "text-only" shows an unfinished link as text instead of an empty link.
  const content = isStreaming
    ? remend(message.content, { linkMode: "text-only" })
    : message.content

  return (
    <div className="flex flex-col gap-3">
      {message.content ? (
        <div className="prose max-w-none wrap-anywhere prose-neutral dark:prose-invert prose-code:before:content-none prose-code:after:content-none prose-pre:whitespace-pre-wrap">
          {/* Plain text until the renderer arrives, which is usually already the case */}
          <Suspense fallback={<p className="whitespace-pre-wrap">{content}</p>}>
            <Markdown>{content}</Markdown>
          </Suspense>
        </div>
      ) : isStreaming ? (
        <div className="w-fit shimmer text-muted-foreground">Thinking…</div>
      ) : (
        !message.error && (
          <div className="text-sm text-muted-foreground italic">Stopped</div>
        )
      )}
      {message.error && (
        <div className="flex items-center gap-2 text-sm text-destructive">
          <AlertCircleIcon className="size-4 shrink-0" />
          {message.error}
        </div>
      )}
      {/* Copies the Markdown source; the negative margin lines the icon up with the text */}
      {message.content && !isStreaming && (
        <CopyButton text={message.content} className="-ml-1.5 self-start" />
      )}
    </div>
  )
}
