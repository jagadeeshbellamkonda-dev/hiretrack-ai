import { useAuth } from '../context/AuthContext.jsx'

export default function HomePage() {
  const { user } = useAuth()
  return (
    <>
      <h1>Welcome, {user.name}</h1>
      <p>You are logged in as {user.email}. Your application board will appear here.</p>
    </>
  )
}
