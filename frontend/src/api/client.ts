let csrfToken: string | null = null

function readCsrfCookie(): string | null {
  const match = document.cookie.match(/(?:^|;\s*)pkm_csrf=([^;]+)/)
  return match ? decodeURIComponent(match[1]) : null
}

csrfToken = readCsrfCookie()

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

export async function apiFetch<T = unknown>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const method = options.method ?? 'GET'
  const headers = new Headers(options.headers)
  if (options.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method.toUpperCase())) {
    const token = csrfToken ?? readCsrfCookie()
    if (token) headers.set('X-CSRF-Token', token)
  }

  const response = await fetch(path, { ...options, headers, credentials: 'include' })

  if (response.status === 401) {
    throw new ApiError('Your session has expired. Please log in again.', 401)
  }
  if (!response.ok) {
    let detail = `Request failed (${response.status})`
    try {
      const data = await response.json()
      if (data.detail) detail = data.detail
    } catch {
      // response was not JSON
    }
    throw new ApiError(detail, response.status)
  }
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

export async function login(username: string, password: string): Promise<void> {
  const body = new URLSearchParams({ username, password })
  const response = await fetch('/auth/login', {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body,
  })
  if (!response.ok) {
    let detail = 'Login failed'
    try {
      const data = await response.json()
      detail = data.detail ?? detail
    } catch {
      // ignore
    }
    throw new ApiError(detail, response.status)
  }
  const data = await response.json()
  csrfToken = data.csrf_token ?? readCsrfCookie()
}

export async function logout(): Promise<void> {
  await apiFetch('/auth/logout', { method: 'POST' })
  csrfToken = null
}

export async function getMe(): Promise<{ username: string }> {
  return apiFetch('/auth/me')
}
