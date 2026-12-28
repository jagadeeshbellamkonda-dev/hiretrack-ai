import { useMutation, useQueryClient } from '@tanstack/react-query'
import { MAX_PDF_BYTES, saveResumeText, uploadResume } from '../api/resume.js'

export default function ResumePanel({ resume }) {
  const queryClient = useQueryClient()

  const save = useMutation({
    mutationFn: async ({ file, content }) => {
      if (!file) return saveResumeText(content)
      // Saves a pointless upload. The server checks the size again.
      if (file.size > MAX_PDF_BYTES) throw new Error('The file is over 5 MB.')
      return uploadResume(file)
    },
    onSuccess: (saved, { form }) => {
      queryClient.setQueryData(['resume'], saved)
      form.reset()
    },
  })

  function handlePaste(event) {
    event.preventDefault()
    const form = event.currentTarget
    save.mutate({ form, content: new FormData(form).get('content') })
  }

  function handleUpload(event) {
    event.preventDefault()
    const form = event.currentTarget
    const file = new FormData(form).get('file')
    save.mutate({ form, file })
  }

  return (
    <section className="panel">
      <h2>Your resume</h2>
      {resume ? (
        <details>
          <summary>Saved. Show the text ({resume.content.length.toLocaleString()} characters)</summary>
          <pre className="resume-text">{resume.content}</pre>
        </details>
      ) : (
        <p className="muted">No resume saved yet. Paste it or upload a PDF.</p>
      )}

      <form className="stack" onSubmit={handlePaste}>
        <div className="field">
          <label htmlFor="content">{resume ? 'Replace with new text' : 'Paste your resume'}</label>
          <textarea id="content" name="content" rows="6" required />
        </div>
        <button className="button button-quiet" disabled={save.isPending}>Save text</button>
      </form>

      <form className="stack" onSubmit={handleUpload}>
        <div className="field">
          <label htmlFor="file">Or upload a PDF (5 MB at most)</label>
          <input id="file" name="file" type="file" accept="application/pdf,.pdf" required />
        </div>
        <button className="button button-quiet" disabled={save.isPending}>Upload PDF</button>
      </form>

      {save.isPending && <p role="status">Saving your resume…</p>}
      {save.isError && <p className="form-error" role="alert">{save.error.message}</p>}
      {save.isSuccess && <p role="status">Resume saved.</p>}
    </section>
  )
}
