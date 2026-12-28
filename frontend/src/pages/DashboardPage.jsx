import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { STAGES } from '../api/applications.js'
import { fetchDashboard } from '../api/dashboard.js'
import { currentWeek } from '../week.js'

const localTime = (value) =>
  new Date(value).toLocaleString(undefined, {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    hour: 'numeric',
    minute: '2-digit',
  })

const plural = (number, one, many) => `${number} ${number === 1 ? one : many}`

export default function DashboardPage() {
  const week = currentWeek()
  const { data, error, isPending, isFetching, refetch } = useQuery({
    queryKey: ['dashboard', week.start, week.end],
    queryFn: () => fetchDashboard(week),
  })

  if (isPending) return <p role="status">Loading your dashboard…</p>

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

  const counts = Object.values(data.stages)
  const total = counts.reduce((sum, count) => sum + count, 0)
  const largest = Math.max(...counts, 1)
  const now = new Date()

  return (
    <div className="dashboard">
      <h1>Dashboard</h1>
      {error && <p className="form-error" role="alert">Could not refresh: {error.message}</p>}
      {total === 0 && (
        <p>
          No applications yet. <Link to="/">Add your first one</Link> to see your numbers.
        </p>
      )}

      <section className="panel">
        <h2>Response rate</h2>
        {data.response_rate === null ? (
          <p>Nothing has been sent yet, so there is no response rate.</p>
        ) : (
          <p className="score">
            <strong>{data.response_rate}%</strong>:{' '}
            {plural(data.replies, 'reply', 'replies')} from {data.sent} sent
          </p>
        )}
      </section>

      <section className="panel">
        <h2>Applications by stage</h2>
        <ul className="bars">
          {STAGES.map((stage) => (
            <li key={stage.id}>
              <span>{stage.label}</span>
              {/* Decoration only: the number beside it says the same. */}
              <span className="bar" aria-hidden="true">
                <span style={{ width: `${(100 * data.stages[stage.id]) / largest}%` }} />
              </span>
              <strong>{data.stages[stage.id]}</strong>
            </li>
          ))}
        </ul>
      </section>

      <section className="panel">
        <h2>Interviews this week</h2>
        {data.interviews.length === 0 ? (
          <p className="muted">No interviews this week.</p>
        ) : (
          <ul className="week">
            {data.interviews.map((interview) => {
              const done = new Date(interview.scheduled_at) < now
              return (
                <li key={interview.id} className={done ? 'done' : undefined}>
                  <strong>{localTime(interview.scheduled_at)}</strong>
                  {done && <span className="tag">Done</span>}
                  <div>{interview.role} at {interview.company}</div>
                  {interview.round && <div className="muted">{interview.round}</div>}
                </li>
              )
            })}
          </ul>
        )}
      </section>
    </div>
  )
}
