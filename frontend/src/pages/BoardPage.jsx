import { useEffect, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { STAGES, fetchApplications, updateApplication } from '../api/applications.js'
import ApplicationDialog from '../components/ApplicationDialog.jsx'

const QUERY_KEY = ['applications']
const MOVE_KEY = ['move-application']
const DRAG_TYPE = 'application/x-hiretrack-id'

export default function BoardPage() {
  const queryClient = useQueryClient()
  const { data, error, isPending, isFetching, refetch } = useQuery({
    queryKey: QUERY_KEY,
    queryFn: fetchApplications,
  })
  const [dialog, setDialog] = useState(null) // null, 'new' or an application id
  const [moveError, setMoveError] = useState('')
  const [movingIds, setMovingIds] = useState([])
  const focusId = useRef(null)

  // A card moved with its dropdown is redrawn in another column. Put the
  // keyboard back on it, so you do not lose your place.
  useEffect(() => {
    if (focusId.current === null) return
    document.getElementById(`stage-${focusId.current}`)?.focus()
    focusId.current = null
  }, [data])

  const setStage = (id, stage) =>
    queryClient.setQueryData(QUERY_KEY, (list) =>
      list?.map((item) => (item.id === id ? { ...item, stage } : item)),
    )

  const move = useMutation({
    mutationKey: MOVE_KEY,
    mutationFn: ({ application, stage }) => updateApplication(application.id, { stage }),
    onMutate: async ({ application, stage }) => {
      setMoveError('')
      setMovingIds((ids) => [...ids, application.id])
      // Stop a running reload from overwriting the card we are about to move.
      await queryClient.cancelQueries({ queryKey: QUERY_KEY })
      setStage(application.id, stage)
    },
    onError: (failure, { application, fromKeyboard }) => {
      // Put back only this card. Other cards may have moved since.
      if (fromKeyboard) focusId.current = application.id
      setStage(application.id, application.stage)
      setMoveError(`Could not move ${application.company}: ${failure.message}`)
    },
    onSettled: (_data, _error, { application }) => {
      setMovingIds((ids) => ids.filter((id) => id !== application.id))
      // Reload after the last move, to pick up changes such as the applied date.
      if (queryClient.isMutating({ mutationKey: MOVE_KEY }) === 1) {
        queryClient.invalidateQueries({ queryKey: QUERY_KEY })
      }
    },
  })

  function moveCard(application, stage, fromKeyboard = false) {
    // One move at a time per card, so "put it back" is always correct.
    if (!application || application.stage === stage || movingIds.includes(application.id)) return
    if (fromKeyboard) focusId.current = application.id
    move.mutate({ application, stage, fromKeyboard })
  }

  function handleDrop(event, stage) {
    event.preventDefault()
    const id = Number(event.dataTransfer.getData(DRAG_TYPE))
    moveCard(data.find((item) => item.id === id), stage)
  }

  if (isPending) return <p role="status">Loading your applications…</p>

  if (!data) {
    return (
      <div className="notice">
        <p role="alert">{error.message}</p>
        <button className="button" onClick={() => refetch()} disabled={isFetching}>
          Try again
        </button>
      </div>
    )
  }

  const editing = data.find((item) => item.id === dialog)

  return (
    <>
      <div className="board-head">
        <h1>Your applications</h1>
        <button className="button" onClick={() => setDialog('new')}>Add application</button>
      </div>

      {error && <p className="form-error" role="alert">Could not refresh: {error.message}</p>}
      {moveError && <p className="form-error" role="alert">{moveError}</p>}
      {data.length === 0 && (
        <p>No applications yet. Add the first job you are interested in.</p>
      )}

      <div className="board">
        {STAGES.map((stage) => {
          const cards = data.filter((item) => item.stage === stage.id)
          return (
            <section
              key={stage.id}
              className="column"
              aria-labelledby={`column-${stage.id}`}
              onDragOver={(event) => {
                if (event.dataTransfer.types.includes(DRAG_TYPE)) event.preventDefault()
              }}
              onDrop={(event) => handleDrop(event, stage.id)}
            >
              <h2 id={`column-${stage.id}`}>
                {stage.label} <span className="count">{cards.length}</span>
              </h2>
              {cards.length === 0 && <p className="muted">Nothing here.</p>}
              <ul>
                {cards.map((application) => (
                  <li
                    key={application.id}
                    className="card"
                    draggable
                    aria-busy={movingIds.includes(application.id)}
                    onDragStart={(event) =>
                      event.dataTransfer.setData(DRAG_TYPE, String(application.id))
                    }
                  >
                    <h3>{application.company}</h3>
                    <p>{application.role}</p>
                    {application.job_url && (
                      <a
                        href={application.job_url}
                        target="_blank"
                        rel="noreferrer"
                        draggable={false}
                      >
                        Job posting
                      </a>
                    )}
                    <label className="card-stage" htmlFor={`stage-${application.id}`}>
                      Stage
                      <select
                        id={`stage-${application.id}`}
                        value={application.stage}
                        onChange={(event) => moveCard(application, event.target.value, true)}
                      >
                        {STAGES.map((option) => (
                          <option key={option.id} value={option.id}>{option.label}</option>
                        ))}
                      </select>
                    </label>
                    <button
                      className="button button-quiet"
                      aria-label={`Edit ${application.role} at ${application.company}`}
                      onClick={() => setDialog(application.id)}
                    >
                      Edit
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          )
        })}
      </div>

      {(dialog === 'new' || editing) && (
        <ApplicationDialog
          key={dialog}
          application={editing ?? null}
          onClose={() => setDialog(null)}
        />
      )}
    </>
  )
}
