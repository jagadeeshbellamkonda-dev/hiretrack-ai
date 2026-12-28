import { request } from './client.js'

export const createMatch = (jobDescription) =>
  request('/matches', { method: 'POST', body: { job_description: jobDescription } })

export const saveMatch = (matchId, details) =>
  request(`/matches/${matchId}/application`, { method: 'POST', body: details })
