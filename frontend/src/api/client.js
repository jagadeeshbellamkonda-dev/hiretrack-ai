// Every call to the backend goes through request(). It adds the login token
// and turns error responses into one ApiError with a readable message.

const TOKEN_KEY = 'hiretrack_token'

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

export async function request(path, { method = 'GET', body } = {}) {
  const headers = {}
  const token = tokenStore.get()
  if (token) headers.Authorization = `Bearer ${token}`
  // For a file upload (FormData) the browser sets the content type itself.
  const isFile = body instanceof FormData
  if (body && !isFile) headers['Content-Type'] = 'application/json'

  let response
  try {
    response = await fetch(`/api/v1${path}`, {
      method,
      headers,
      body: isFile ? body : body && JSON.stringify(body),
    })
  } catch {
    throw new ApiError('Could not reach the server. Check your connection and try again.', 0)
  }

  const data = await response.json().catch(() => null)
  if (!response.ok) throw new ApiError(errorMessage(data), response.status)
  return data
}

function errorMessage(data) {
  if (typeof data?.detail === 'string') return data.detail
  // FastAPI reports invalid fields as a list.
  if (Array.isArray(data?.detail)) {
    return data.detail.map((item) => item.msg.replace(/^Value error, /, '')).join('. ')
  }
  return 'The server is not responding properly. Please try again in a moment.'
}
