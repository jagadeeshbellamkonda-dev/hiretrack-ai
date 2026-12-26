import { request } from './client.js'

export const STAGES = [
  { id: 'WISHLIST', label: 'Wishlist' },
  { id: 'APPLIED', label: 'Applied' },
  { id: 'INTERVIEW', label: 'Interview' },
  { id: 'OFFER', label: 'Offer' },
  { id: 'REJECTED', label: 'Rejected' },
]

export const fetchApplications = () => request('/applications')

export const createApplication = (details) =>
  request('/applications', { method: 'POST', body: details })

export const updateApplication = (id, changes) =>
  request(`/applications/${id}`, { method: 'PATCH', body: changes })

export const deleteApplication = (id) => request(`/applications/${id}`, { method: 'DELETE' })

export const addInterview = (applicationId, details) =>
  request(`/applications/${applicationId}/interviews`, { method: 'POST', body: details })

export const deleteInterview = (applicationId, interviewId) =>
  request(`/applications/${applicationId}/interviews/${interviewId}`, { method: 'DELETE' })
