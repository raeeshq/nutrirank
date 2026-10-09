import { useState } from "react"

import { AppBrand } from "@/components/app-brand"
import { LoginForm } from "@/components/login-form"
import { SignupForm } from "@/components/signup-form"
import { ThemeToggle } from "@/components/theme-toggle"

export function AuthPage() {
  const [mode, setMode] = useState<"login" | "signup">("login")

  return (
    <div className="flex min-h-svh w-full flex-col">
      {/* Same brand and theme toggle placement as the home screen */}
      <header className="flex h-14 shrink-0 items-center justify-between px-4">
        <AppBrand />
        <ThemeToggle className="mr-1" />
      </header>
      <main className="flex flex-1 items-center justify-center px-4 pb-14">
        <div className="w-full max-w-sm">
          {mode === "login" ? (
            <LoginForm onSwitch={() => setMode("signup")} />
          ) : (
            <SignupForm onSwitch={() => setMode("login")} />
          )}
        </div>
      </main>
    </div>
  )
}
