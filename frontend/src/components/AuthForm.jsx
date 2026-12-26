import { useMutation } from '@tanstack/react-query'

// Shared by the login and signup pages. Each page passes its own fields.
export default function AuthForm({ title, fields, submitLabel, busyLabel, onSubmit, footer }) {
  const mutation = useMutation({ mutationFn: onSubmit })

  function handleSubmit(event) {
    event.preventDefault()
    mutation.mutate(Object.fromEntries(new FormData(event.currentTarget)))
  }

  return (
    <main className="auth">
      <p className="brand">HireTrack AI</p>
      <form className="auth-form" onSubmit={handleSubmit}>
        <h1>{title}</h1>
        {fields.map(({ label, hint, ...input }) => (
          <div className="field" key={input.name}>
            <label htmlFor={input.name}>{label}</label>
            <input
              id={input.name}
              required
              aria-describedby={hint && `${input.name}-hint`}
              {...input}
            />
            {hint && <small id={`${input.name}-hint`}>{hint}</small>}
          </div>
        ))}
        {mutation.isError && <p className="form-error" role="alert">{mutation.error.message}</p>}
        <button className="button" disabled={mutation.isPending}>
          {mutation.isPending ? busyLabel : submitLabel}
        </button>
      </form>
      <p>{footer}</p>
    </main>
  )
}
