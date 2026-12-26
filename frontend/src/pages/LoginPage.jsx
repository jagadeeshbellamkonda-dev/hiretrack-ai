import { Link } from 'react-router-dom'
import AuthForm from '../components/AuthForm.jsx'
import { useAuth } from '../context/AuthContext.jsx'

const fields = [
  { name: 'email', label: 'Email', type: 'email', autoComplete: 'email' },
  { name: 'password', label: 'Password', type: 'password', autoComplete: 'current-password' },
]

export default function LoginPage() {
  const { login } = useAuth()
  return (
    <AuthForm
      title="Log in"
      fields={fields}
      submitLabel="Log in"
      busyLabel="Logging in…"
      onSubmit={login}
      footer={<>New here? <Link to="/signup">Create an account</Link></>}
    />
  )
}
