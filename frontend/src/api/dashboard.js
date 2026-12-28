import { request } from './client.js'

export const fetchDashboard = ({ start, end }) =>
  request(`/dashboard?${new URLSearchParams({ start, end })}`)
