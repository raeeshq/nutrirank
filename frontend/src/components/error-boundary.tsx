import { Component, type ReactNode } from "react"
import { AlertCircleIcon } from "lucide-react"

import { Button } from "@/components/ui/button"

/**
 * Show a recovery screen instead of a blank page when rendering crashes.
 *
 * React has no hook for this, so it has to be a class component.
 */
export class ErrorBoundary extends Component<
  { children: ReactNode },
  { hasError: boolean }
> {
  state = { hasError: false }

  static getDerivedStateFromError() {
    return { hasError: true }
  }

  render() {
    if (!this.state.hasError) {
      return this.props.children
    }

    return (
      <div className="flex min-h-svh flex-col items-center justify-center gap-6 px-4 text-center">
        <AlertCircleIcon className="size-8 text-destructive" />
        <div className="flex flex-col gap-2">
          <h1 className="text-2xl font-light tracking-tight">
            Something went wrong
          </h1>
          <p className="text-sm text-muted-foreground">
            Reloading the page usually fixes it. Your saved chats are safe.
          </p>
        </div>
        <Button onClick={() => window.location.reload()}>Reload</Button>
      </div>
    )
  }
}
