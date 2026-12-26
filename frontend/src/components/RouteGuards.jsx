import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'

// These only decide which page to show. The real protection is in the backend,
// which checks the token on every request.

export function RequireAuth() {
  const { isLoggedIn, user, error, retry } = useAuth()

  if (!isLoggedIn) return <Navigate to="/login" replace />
  if (user) return <Outlet />
  if (error) {
    return (
      <main className="centered">
        <p role="alert">{error.message}</p>
        <button className="button" onClick={() => retry()}>Try again</button>
      </main>
    )
  }
  return <main className="centered" role="status">Loading your account…</main>
}

export function GuestOnly() {
  const { isLoggedIn } = useAuth()
  return isLoggedIn ? <Navigate to="/" replace /> : <Outlet />
}
