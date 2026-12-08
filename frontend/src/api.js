const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8001'

export async function apiFetch(path, options = {}) {
  const token = sessionStorage.getItem('facelog_access_token')
  const headers = new Headers(options.headers || {})

  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  const url = path.startsWith('http')
    ? path
    : `${API_URL}${path}`

  return fetch(url, {
    ...options,
    headers
  })
}
