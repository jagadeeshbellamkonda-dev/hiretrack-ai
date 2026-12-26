import { Link } from 'react-router-dom'
import AuthForm from '../components/AuthForm.jsx'
import { useAuth } from '../context/AuthContext.jsx'

const fields = [
  { name: 'name', label: 'Name', type: 'text', autoComplete: 'name', maxLength: 100 },
  { name: 'email', label: 'Email', type: 'email', autoComplete: 'email' },
  {
    name: 'password',
    label: 'Password',
    type: 'password',
    autoComplete: 'new-password',
    minLength: 8,
    hint: 'At least 8 characters',
  },
]

export default function SignupPage() {
  const { signup } = useAuth()
  return (
    <AuthForm
      title="Create your account"
      fields={fields}
      submitLabel="Create account"
      busyLabel="Creating account…"
      onSubmit={signup}
      footer={<>Already have an account? <Link to="/login">Log in</Link></>}
    />
  )
}
