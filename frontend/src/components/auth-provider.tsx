import * as React from "react"
import type { Session } from "@supabase/supabase-js"

import { supabase } from "@/lib/supabase"

type AuthProviderState = {
  // undefined while the stored session is loading, null when signed out
  session: Session | null | undefined
}

const AuthProviderContext = React.createContext<AuthProviderState | undefined>(
  undefined
)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [session, setSession] = React.useState<Session | null>()

  React.useEffect(() => {
    // Fires once with the stored session, then on every sign in, sign out and token refresh
    const { data } = supabase.auth.onAuthStateChange((_event, session) => {
      setSession(session)
    })

    return () => {
      data.subscription.unsubscribe()
    }
  }, [])

  const value = React.useMemo(() => ({ session }), [session])

  return (
    <AuthProviderContext.Provider value={value}>
      {children}
    </AuthProviderContext.Provider>
  )
}

export const useAuth = () => {
  const context = React.useContext(AuthProviderContext)

  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider")
  }

  return context
}
