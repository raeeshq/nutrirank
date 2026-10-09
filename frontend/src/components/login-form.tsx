import { useState } from "react"

import { AuthCard } from "@/components/auth-card"
import { Button } from "@/components/ui/button"
import {
  Field,
  FieldError,
  FieldGroup,
  FieldLabel,
} from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { supabase } from "@/lib/supabase"

export function LoginForm({ onSwitch }: { onSwitch: () => void }) {
  const [error, setError] = useState<string | null>(null)
  const [isPending, setIsPending] = useState(false)

  async function handleSubmit(event: React.SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)

    setError(null)
    setIsPending(true)
    const { error } = await supabase.auth.signInWithPassword({
      email: String(form.get("email")),
      password: String(form.get("password")),
    })
    setIsPending(false)

    // On success the AuthProvider receives the new session and App shows the home page
    if (error) {
      setError(error.message)
    }
  }

  return (
    <AuthCard
      title="Welcome back"
      description="Sign in to ask questions about your nutrition research library."
      footer={
        <>
          Don&apos;t have an account?{" "}
          <button
            type="button"
            onClick={onSwitch}
            className="cursor-pointer font-medium text-foreground underline-offset-4 hover:underline"
          >
            Sign up
          </button>
        </>
      }
    >
      <form onSubmit={handleSubmit}>
        <FieldGroup>
          <Field>
            <FieldLabel htmlFor="email">Email</FieldLabel>
            <Input
              id="email"
              name="email"
              type="email"
              autoComplete="email"
              placeholder="you@example.com"
              required
              className="h-10 rounded-xl px-3.5"
            />
          </Field>
          <Field>
            <FieldLabel htmlFor="password">Password</FieldLabel>
            <Input
              id="password"
              name="password"
              type="password"
              autoComplete="current-password"
              required
              className="h-10 rounded-xl px-3.5"
            />
          </Field>
          <Field>
            <FieldError>{error}</FieldError>
            <Button
              type="submit"
              disabled={isPending}
              className="h-10 rounded-full"
            >
              Sign in
            </Button>
          </Field>
        </FieldGroup>
      </form>
    </AuthCard>
  )
}
