import { request } from './client.js'

export const MAX_PDF_BYTES = 5 * 1024 * 1024

// "No resume yet" is a normal answer, not an error.
export const fetchResume = () =>
  request('/resumes/active').catch((error) => {
    if (error.status === 404) return null
    throw error
  })

export const saveResumeText = (content) =>
  request('/resumes', { method: 'POST', body: { content } })

export const uploadResume = (file) => {
  const body = new FormData()
  body.append('file', file)
  return request('/resumes/pdf', { method: 'POST', body })
}
