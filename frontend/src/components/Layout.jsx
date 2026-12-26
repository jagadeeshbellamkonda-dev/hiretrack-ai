import { Outlet } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'

export default function Layout() {
  const { user, logout } = useAuth()

  return (
    <>
      <header className="topbar">
        <span className="brand">HireTrack AI</span>
        <div className="topbar-account">
          <span className="topbar-name">{user.name}</span>
          <button className="button button-quiet" onClick={logout}>Log out</button>
        </div>
      </header>
      <main className="page">
        <Outlet />
      </main>
    </>
  )
}
