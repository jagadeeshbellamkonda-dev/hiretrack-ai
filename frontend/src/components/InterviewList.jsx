import { useMutation, useQueryClient } from '@tanstack/react-query'
import { addInterview, deleteInterview } from '../api/applications.js'

// The server sends UTC. The browser shows it in your own timezone.
const localTime = (value) =>
  new Date(value).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })

export default function InterviewList({ application }) {
  const queryClient = useQueryClient()
  const refresh = () => queryClient.invalidateQueries({ queryKey: ['applications'] })

  const add = useMutation({
    mutationFn: ({ details }) => addInterview(application.id, details),
    onSuccess: (_data, { form }) => {
      form.reset()
      return refresh()
    },
  })
  const remove = useMutation({
    mutationFn: (interviewId) => deleteInterview(application.id, interviewId),
    onSuccess: refresh,
  })
  const error = add.error || remove.error

  function handleSubmit(event) {
    event.preventDefault()
    const form = event.currentTarget
    const { when, round, notes } = Object.fromEntries(new FormData(form))
    // toISOString() turns your local time into UTC, marked with a Z.
    add.mutate({ form, details: { scheduled_at: new Date(when).toISOString(), round, notes } })
  }

  function handleRemove(interview) {
    if (window.confirm(`Remove the interview on ${localTime(interview.scheduled_at)}?`)) {
      remove.mutate(interview.id)
    }
  }

  return (
    <section className="interviews">
      <h3>Interviews</h3>
      {application.interviews.length === 0 ? (
        <p className="muted">No interviews yet.</p>
      ) : (
        <ul>
          {application.interviews.map((interview) => (
            <li key={interview.id}>
              <div>
                <strong>{localTime(interview.scheduled_at)}</strong>
                {interview.round && <div>{interview.round}</div>}
                {interview.notes && <div className="muted">{interview.notes}</div>}
              </div>
              <button
                type="button"
                className="button button-quiet"
                disabled={remove.isPending}
                onClick={() => handleRemove(interview)}
              >
                Remove
              </button>
            </li>
          ))}
        </ul>
      )}
      <form className="stack" onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="when">Date and time (your local time)</label>
          <input id="when" name="when" type="datetime-local" required />
        </div>
        <div className="field">
          <label htmlFor="round">Round</label>
          <input id="round" name="round" />
        </div>
        <div className="field">
          <label htmlFor="interview-notes">Interview notes</label>
          <input id="interview-notes" name="notes" />
        </div>
        {error && <p className="form-error" role="alert">{error.message}</p>}
        <button className="button button-quiet" disabled={add.isPending}>
          {add.isPending ? 'Adding…' : 'Add interview'}
        </button>
      </form>
    </section>
  )
}
