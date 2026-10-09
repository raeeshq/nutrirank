import { LeafIcon } from "lucide-react"
import { cn } from "cn"

export function AppBrand({ className }: { className?: string }) {
  return (
    <div className={cn("flex items-center gap-2.5", className)}>
      <div className="flex size-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
        <LeafIcon className="size-4" />
      </div>
      <div className="grid leading-tight">
        <span className="text-sm font-medium">NutriRank</span>
        <span className="text-xs text-muted-foreground">
          Evidence-based answers
        </span>
      </div>
    </div>
  )
}
