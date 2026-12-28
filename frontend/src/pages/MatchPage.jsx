import { skipToken, useMutation, useMutationState, useQuery, useQueryClient } from '@tanstack/react-query'
import { tokenStore } from '../api/client.js'
import { createMatch } from '../api/matches.js'
import { fetchResume } from '../api/resume.js'
import MatchResult from '../components/MatchResult.jsx'
import ResumePanel from '../components/ResumePanel.jsx'

const RUN_KEY = ['create-match']

// Keeps a value while you visit other pages. It is gone after a reload or log out.
function useKept(key) {
  return useQuery({ queryKey: [key], queryFn: skipToken, gcTime: Infinity }).data
}

export default function MatchPage() {
  const queryClient = useQueryClient()
  const resume = useQuery({ queryKey: ['resume'], queryFn: fetchResume })
  const match = useKept('match')
  const draft = useKept('match-draft') ?? ''

  const create = useMutation({
    mutationKey: RUN_KEY,
    mutationFn: createMatch,
    onMutate: () => {
      queryClient.setQueryData(['match'], null) // Hide the previous result.
      return { token: tokenStore.get() }
    },
    onSuccess: (result, _job, { token }) => {
      // If you logged out while waiting, the next person must not see this.
      if (tokenStore.get() === token) queryClient.setQueryData(['match'], result)
    },
  })
  // Read from the shared cache, so the waiting message survives switching pages.
  const lastRun = useMutationState({
    filters: { mutationKey: RUN_KEY },
    select: (mutation) => mutation.state,
  }).at(-1)
  const waiting = lastRun?.status === 'pending'

  function handleSubmit(event) {
    event.preventDefault()
    create.mutate(draft)
  }

  if (resume.isPending) return <p role="status">Loading your resume…</p>

  if (resume.data === undefined) {
    return (
      <div className="notice">
        <p role="alert">{resume.error.message}</p>
        <button className="button" onClick={() => resume.refetch()} disabled={resume.isFetching}>
          Try again
        </button>
      </div>
    )
  }

  return (
    <div className="match">
      <h1>Resume Match</h1>
      <ResumePanel resume={resume.data} />

      <section className="panel">
        <h2>Job description</h2>
        <form className="stack" onSubmit={handleSubmit}>
          <div className="field">
            <label htmlFor="job">Paste the job posting</label>
            <textarea
              id="job"
              rows="8"
              required
              value={draft}
              onChange={(event) => queryClient.setQueryData(['match-draft'], event.target.value)}
            />
            <small>{draft.length.toLocaleString()} of 15,000 characters</small>
          </div>
          {!resume.data && <p className="muted">Save your resume first.</p>}
          {lastRun?.status === 'error' && (
            <p className="form-error" role="alert">{lastRun.error.message}</p>
          )}
          <button className="button" disabled={waiting || !resume.data}>
            {waiting ? 'Comparing…' : 'Compare with my resume'}
          </button>
          {waiting && (
            <p role="status">
              The AI is reading your resume and the job. A local model can take a minute or two.
            </p>
          )}
        </form>
      </section>

      {match && <MatchResult key={match.id} match={match} />}
    </div>
  )
}
