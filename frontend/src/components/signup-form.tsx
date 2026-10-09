import { useState } from "react"

import { AuthCard } from "@/components/auth-card"
import { Button } from "@/components/ui/button"
import {
  Field,
  FieldDescription,
  FieldError,
  FieldGroup,
  FieldLabel,
} from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { supabase } from "@/lib/supabase"

export function SignupForm({ onSwitch }: { onSwitch: () => void }) {
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [isPending, setIsPending] = useState(false)

  async function handleSubmit(event: React.SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const password = String(form.get("password"))

    setNotice(null)
    if (password !== form.get("confirm-password")) {
      setError("Passwords do not match.")
      return
    }

    setError(null)
    setIsPending(true)
    const { data, error } = await supabase.auth.signUp({
      email: String(form.get("email")),
      password,
      options: { emailRedirectTo: window.location.origin },
    })
    setIsPending(false)

    // With "Confirm email" off a session comes back and App shows the home page;
    // with it on there is no session until the user clicks the emailed link
    if (error) {
      setError(error.message)
    } else if (!data.session) {
      setNotice("Check your email to confirm your account.")
    }
  }

  return (
    <AuthCard
      title="Create your account"
      description="Get answers drawn from thousands of nutrition research articles."
      footer={
        <>
          Already have an account?{" "}
          <button
            type="button"
            onClick={onSwitch}
            className="cursor-pointer font-medium text-foreground underline-offset-4 hover:underline"
          >
            Sign in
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
              autoComplete="new-password"
              minLength={8}
              required
              className="h-10 rounded-xl px-3.5"
            />
            <FieldDescription>At least 8 characters.</FieldDescription>
          </Field>
          <Field>
            <FieldLabel htmlFor="confirm-password">Confirm password</FieldLabel>
            <Input
              id="confirm-password"
              name="confirm-password"
              type="password"
              autoComplete="new-password"
              required
              className="h-10 rounded-xl px-3.5"
            />
          </Field>
          <Field>
            <FieldError>{error}</FieldError>
            {notice && (
              <FieldDescription role="status" className="text-center">
                {notice}
              </FieldDescription>
            )}
            <Button
              type="submit"
              disabled={isPending}
              className="h-10 rounded-full"
            >
              Create account
            </Button>
          </Field>
        </FieldGroup>
      </form>
    </AuthCard>
  )
}
