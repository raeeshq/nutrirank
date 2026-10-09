import { useId } from "react"
import { cn } from "cn"

import { useTheme } from "@/components/theme-provider"
import { Button } from "@/components/ui/button"

// lucide's sun rays, so the light state matches the app's other icons
const SUN_RAYS = [
  "M12 2v2",
  "M12 20v2",
  "m4.93 4.93 1.41 1.41",
  "m17.66 17.66 1.41 1.41",
  "M2 12h2",
  "M20 12h2",
  "m6.34 17.66-1.41 1.41",
  "m19.07 4.93-1.41 1.41",
]

export function ThemeToggle({ className }: { className?: string }) {
  const { resolvedTheme, setTheme } = useTheme()
  const isDark = resolvedTheme === "dark"
  const maskId = useId()

  return (
    <Button
      variant="ghost"
      size="icon"
      onClick={() => setTheme(isDark ? "light" : "dark")}
      aria-label={isDark ? "Switch to light theme" : "Switch to dark theme"}
      // The theme provider skips this element when it pauses transitions, so the icon can animate
      data-theme-toggle
      className={cn("text-icon hover:text-foreground", className)}
    >
      {/* One disc: a small sun in light mode. In dark mode it grows and a masked circle slides over it to leave a crescent moon */}
      <svg
        viewBox="0 0 24 24"
        aria-hidden="true"
        className="size-5 overflow-visible"
      >
        <mask id={maskId}>
          <rect width="24" height="24" fill="white" />
          <circle
            cx="16.5"
            cy="7.5"
            r="6.4"
            fill="black"
            className={cn(
              "transition-transform duration-500 ease-ios",
              !isDark && "translate-x-[9px] -translate-y-[9px]"
            )}
          />
        </mask>
        {/* The rays share the mask so the cut also hides them while they fade */}
        <g mask={`url(#${maskId})`}>
          <circle
            cx="12"
            cy="12"
            r="9"
            fill="currentColor"
            className={cn(
              "origin-center transition-transform duration-500 ease-ios",
              !isDark && "scale-50"
            )}
          />
          <g
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            className={cn(
              "origin-center transition-[rotate,scale,opacity] duration-500 ease-ios",
              isDark ? "scale-60 -rotate-45 opacity-0" : "delay-75"
            )}
          >
            {SUN_RAYS.map((d) => (
              <path key={d} d={d} />
            ))}
          </g>
        </g>
      </svg>
    </Button>
  )
}
