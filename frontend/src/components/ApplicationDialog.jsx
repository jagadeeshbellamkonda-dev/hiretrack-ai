import { useEffect, useRef } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import {
  STAGES,
  createApplication,
  deleteApplication,
  updateApplication,
} from '../api/applications.js'
import InterviewList from './InterviewList.jsx'

// application is null when adding a new one.
export default function ApplicationDialog({ application, onClose }) {
  const dialog = useRef(null)
  const queryClient = useQueryClient()
  const refresh = () => queryClient.invalidateQueries({ queryKey: ['applications'] })

  useEffect(() => {
    if (!dialog.current.open) dialog.current.showModal()
  }, [])

  const save = useMutation({
    mutationFn: (details) =>
      application ? updateApplication(application.id, details) : createApplication(details),
    onSuccess: async () => {
      await refresh()
      onClose()
    },
  })
  const remove = useMutation({
    mutationFn: () => deleteApplication(application.id),
    onSuccess: async () => {
      await refresh()
      onClose()
    },
  })
  const error = save.error || remove.error
  const busy = save.isPending || remove.isPending

  function handleSubmit(event) {
    event.preventDefault()
    const details = Object.fromEntries(new FormData(event.currentTarget))
    // An empty date input gives "", but the API expects null.
    save.mutate({ ...details, applied_date: details.applied_date || null })
  }

  function handleDelete() {
    const question = `Delete ${application.role} at ${application.company}, including its interviews?`
    if (window.confirm(question)) remove.mutate()
  }

  return (
    <dialog ref={dialog} className="dialog" aria-labelledby="dialog-title" onClose={onClose}>
      <div className="dialog-head">
        <h2 id="dialog-title">{application ? 'Edit application' : 'Add application'}</h2>
        <button type="button" className="button button-quiet" onClick={onClose}>
          Close
        </button>
      </div>

      <form className="stack" onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="company">Company</label>
          <input id="company" name="company" required defaultValue={application?.company} />
        </div>
        <div className="field">
          <label htmlFor="role">Role</label>
          <input id="role" name="role" required defaultValue={application?.role} />
        </div>
        <div className="field">
          <label htmlFor="stage">Stage</label>
          <select id="stage" name="stage" defaultValue={application?.stage ?? 'WISHLIST'}>
            {STAGES.map((stage) => (
              <option key={stage.id} value={stage.id}>{stage.label}</option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="job_url">Job link</label>
          <input
            id="job_url"
            name="job_url"
            type="url"
            placeholder="https://"
            defaultValue={application?.job_url ?? ''}
          />
        </div>
        <div className="field">
          <label htmlFor="applied_date">Applied date</label>
          <input
            id="applied_date"
            name="applied_date"
            type="date"
            defaultValue={application?.applied_date ?? ''}
          />
        </div>
        <div className="field">
          <label htmlFor="notes">Notes</label>
          <textarea id="notes" name="notes" rows="3" defaultValue={application?.notes ?? ''} />
        </div>
        {error && <p className="form-error" role="alert">{error.message}</p>}
        <div className="actions">
          <button className="button" disabled={busy}>
            {save.isPending ? 'Saving…' : 'Save'}
          </button>
          {application && (
            <button
              type="button"
              className="button button-danger"
              disabled={busy}
              onClick={handleDelete}
            >
              {remove.isPending ? 'Deleting…' : 'Delete'}
            </button>
          )}
        </div>
      </form>

      {application ? (
        <InterviewList application={application} />
      ) : (
        <p className="muted">Save the application first, then you can add interviews.</p>
      )}
    </dialog>
  )
}
