export interface User {
  id: string
  username: string
  nickname: string
  color: string
}

export interface AuthResult {
  user: User
  token: string
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem('wall-token')
  const response = await fetch(path, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  })

  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(body.detail || `请求失败 (${response.status})`)
  }

  if (response.status === 204) {
    return undefined as T
  }
  return (await response.json()) as T
}

export function register(
  username: string,
  email: string,
  password: string,
  nickname?: string,
) {
  return request<{ detail: string }>('/api/auth/register', {
    method: 'POST',
    body: JSON.stringify({
      username,
      email,
      password,
      nickname: nickname || undefined,
    }),
  })
}

export function verifyRegister(email: string, code: string) {
  return request<AuthResult>('/api/auth/register/verify', {
    method: 'POST',
    body: JSON.stringify({ email, code }),
  })
}

export function login(username: string, password: string) {
  return request<AuthResult>('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  })
}

export function logout() {
  return request<void>('/api/auth/logout', { method: 'POST' })
}

export function me() {
  return request<User>('/api/auth/me')
}
