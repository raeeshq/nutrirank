import * as React from "react"
import { cn } from "cn"

// The documents are NutritionFacts.org articles; these are among their most covered subjects
const TOPICS = [
  "nutrition",
  "cancer prevention",
  "heart health",
  "diabetes",
  "healthy aging",
  "weight loss",
]

// How long each topic stays on screen, and how long it takes to fade out
const TOPIC_DURATION = 3000
const EXIT_DURATION = 300

export function ChatWelcome({ className }: { className?: string }) {
  const [index, setIndex] = React.useState(0)
  const [isLeaving, setIsLeaving] = React.useState(false)

  React.useEffect(() => {
    // People who prefer reduced motion see the first topic only
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      return
    }

    let exitTimer: number | undefined
    const interval = window.setInterval(() => {
      setIsLeaving(true)
      exitTimer = window.setTimeout(() => {
        setIndex((current) => (current + 1) % TOPICS.length)
        setIsLeaving(false)
      }, EXIT_DURATION)
    }, TOPIC_DURATION)

    return () => {
      window.clearInterval(interval)
      window.clearTimeout(exitTimer)
    }
  }, [])

  return (
    <h1
      className={cn(
        "text-center text-3xl font-light tracking-tight text-balance text-foreground motion-safe:animate-in motion-safe:duration-700 motion-safe:fade-in motion-safe:slide-in-from-bottom-2 sm:text-4xl",
        className
      )}
    >
      {/* Screen readers get one stable heading instead of the rotating text */}
      <span className="sr-only">
        What would you like to know about nutrition and health?
      </span>
      <span aria-hidden className="block">
        What would you like to know about
      </span>
      <span
        aria-hidden
        // A new key remounts the topic so its entrance animation plays again
        key={index}
        className={cn(
          "block",
          isLeaving
            ? "animate-out duration-300 fill-mode-forwards blur-out-sm fade-out slide-out-to-top-2"
            : "motion-safe:animate-in motion-safe:duration-500 motion-safe:blur-in-sm motion-safe:fade-in motion-safe:slide-in-from-bottom-2"
        )}
      >
        {TOPICS[index]}?
      </span>
    </h1>
  )
}
