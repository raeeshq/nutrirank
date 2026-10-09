import { useAuth } from "@/components/auth-provider"
import { AuthPage } from "@/pages/auth"
import { HomePage } from "@/pages/home"

export function App() {
  const { session } = useAuth()

  // Render nothing until the stored session has loaded, so the login screen doesn't flash
  if (session === undefined) {
    return null
  }

  return session ? <HomePage /> : <AuthPage />
}

export default App
