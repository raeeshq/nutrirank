import * as React from "react"
import { CheckIcon, CopyIcon } from "lucide-react"
import { cn } from "cn"

import { Button } from "@/components/ui/button"
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip"

// How long the result of a copy stays on screen
const FEEDBACK_DURATION = 2000

const LABELS = {
  idle: "Copy",
  copied: "Copied",
  failed: "Couldn't copy",
}

export function CopyButton({
  text,
  className,
}: {
  text: string
  className?: string
}) {
  const [state, setState] = React.useState<keyof typeof LABELS>("idle")
  const timerRef = React.useRef<number | undefined>(undefined)

  React.useEffect(() => () => window.clearTimeout(timerRef.current), [])

  async function copy() {
    try {
      await navigator.clipboard.writeText(text)
      setState("copied")
    } catch {
      // The browser can refuse, e.g. when the page isn't focused
      setState("failed")
    }
    window.clearTimeout(timerRef.current)
    timerRef.current = window.setTimeout(
      () => setState("idle"),
      FEEDBACK_DURATION
    )
  }

  return (
    <Tooltip>
      <TooltipTrigger
        // Stay open after the click, so the tooltip can confirm the copy
        closeOnClick={false}
        render={
          <Button
            type="button"
            variant="ghost"
            size="icon-sm"
            onClick={copy}
            aria-label={LABELS[state]}
            className={cn("text-icon hover:text-foreground", className)}
          />
        }
      >
        {state === "copied" ? <CheckIcon /> : <CopyIcon />}
      </TooltipTrigger>
      <TooltipContent>{LABELS[state]}</TooltipContent>
    </Tooltip>
  )
}
