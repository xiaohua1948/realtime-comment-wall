export interface User {
  id: string
  username: string
  email: string
  nickname: string
  color: string
  avatarUrl: string
  bio: string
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

export function updateProfile(nickname: string, bio: string) {
  return request<{ user: User }>('/api/auth/profile', {
    method: 'PUT',
    body: JSON.stringify({ nickname, bio }),
  })
}

export function uploadAvatar(file: File) {
  const form = new FormData()
  form.append('file', file)
  const token = localStorage.getItem('wall-token')
  return fetch('/api/auth/avatar', {
    method: 'POST',
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    body: form,
  }).then(async (response) => {
    if (!response.ok) {
      const body = await response.json().catch(() => ({}))
      throw new Error(body.detail || `上传失败 (${response.status})`)
    }
    return (await response.json()) as { user: User }
  })
}
