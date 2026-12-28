import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { saveMatch } from '../api/matches.js'

export default function MatchResult({ match }) {
  const [copyNote, setCopyNote] = useState('')

  async function copy(text, number) {
    try {
      await navigator.clipboard.writeText(text)
      setCopyNote(`Bullet ${number} copied.`)
    } catch {
      setCopyNote('Could not copy. Select the text and copy it yourself.')
    }
  }

  return (
    <section className="panel" aria-labelledby="result-title">
      <h2 id="result-title">Your match</h2>
      {match.provider === 'fake' ? (
        <p className="warning">
          <strong>Sample data.</strong> The fake provider made this. It is not a real analysis of
          your resume or this job.
        </p>
      ) : (
        <p className="muted">Made by: {match.provider ?? 'provider not recorded'}</p>
      )}

      <p className="score">
        <strong>{match.fit_score}</strong> out of 100
      </p>

      <h3>Missing skills</h3>
      {match.missing_skills.length === 0 ? (
        <p className="muted">None found.</p>
      ) : (
        <ul>
          {match.missing_skills.map((skill) => (
            <li key={skill}>{skill}</li>
          ))}
        </ul>
      )}

      <h3>Tailored bullet points</h3>
      <p>Check that each bullet is true before you use it.</p>
      <ol className="bullets">
        {match.bullets.map((bullet, index) => (
          <li key={index}>
            <p>{bullet.text}</p>
            {bullet.warning && <p className="warning">{bullet.warning}</p>}
            <button
              type="button"
              className="button button-quiet"
              aria-label={`Copy bullet ${index + 1}`}
              onClick={() => copy(bullet.text, index + 1)}
            >
              Copy
            </button>
          </li>
        ))}
      </ol>
      <p className="muted" role="status">{copyNote}</p>

      <SaveToWishlist match={match} />
    </section>
  )
}

function SaveToWishlist({ match }) {
  const queryClient = useQueryClient()
  const save = useMutation({
    mutationFn: (details) => saveMatch(match.id, details),
    onSuccess: (application) => {
      queryClient.setQueryData(['match'], (current) =>
        current?.id === match.id ? { ...current, application_id: application.id } : current,
      )
      queryClient.invalidateQueries({ queryKey: ['applications'] })
    },
  })

  if (match.application_id) {
    return (
      <p role="status">
        Saved to your Wishlist. <Link to="/">See your applications</Link>
      </p>
    )
  }

  function handleSubmit(event) {
    event.preventDefault()
    save.mutate(Object.fromEntries(new FormData(event.currentTarget)))
  }

  return (
    <form className="stack" onSubmit={handleSubmit}>
      <h3>Save to Wishlist</h3>
      <div className="field">
        <label htmlFor="company">Company</label>
        <input id="company" name="company" required />
      </div>
      <div className="field">
        <label htmlFor="role">Role</label>
        <input id="role" name="role" required />
      </div>
      {save.isError && <p className="form-error" role="alert">{save.error.message}</p>}
      <button className="button" disabled={save.isPending}>
        {save.isPending ? 'Saving…' : 'Save to Wishlist'}
      </button>
    </form>
  )
}
