import { request } from './client.js'

export const signup = (details) => request('/auth/signup', { method: 'POST', body: details })
export const login = (details) => request('/auth/login', { method: 'POST', body: details })
export const fetchMe = () => request('/auth/me')
