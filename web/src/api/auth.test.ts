import { beforeEach, describe, expect, it, vi } from 'vitest'
import { login, me, register, verifyRegister } from './auth'

const tokens = new Map<string, string>()

vi.stubGlobal('localStorage', {
  getItem: (key: string) => tokens.get(key) ?? null,
  setItem: (key: string, value: string) => tokens.set(key, value),
  removeItem: (key: string) => tokens.delete(key),
})

describe('auth api', () => {
  beforeEach(() => {
    tokens.clear()
    vi.restoreAllMocks()
  })

  it('posts credentials and returns auth result', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          user: { id: 'u1', username: 'alice', nickname: 'Alice', color: '#fff' },
          token: 'token-1',
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    )
    vi.stubGlobal('fetch', fetchMock)

    const result = await login('alice', 'secret123')

    expect(result.token).toBe('token-1')
    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit]
    expect(url).toBe('/api/auth/login')
    expect(options.method).toBe('POST')
    expect(JSON.parse(options.body as string)).toEqual({
      username: 'alice',
      password: 'secret123',
    })
  })

  it('sends bearer token for authenticated requests', async () => {
    tokens.set('wall-token', 'token-2')
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({ id: 'u1', username: 'alice', nickname: 'Alice', color: '#fff' }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    )
    vi.stubGlobal('fetch', fetchMock)

    await me()

    const [, options] = fetchMock.mock.calls[0] as [string, RequestInit]
    expect((options.headers as Record<string, string>).Authorization).toBe('Bearer token-2')
  })

  it('posts email registration and returns pending detail', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ detail: '验证码已发送到邮箱，请查收' }), {
        status: 202,
        headers: { 'Content-Type': 'application/json' },
      }),
    )
    vi.stubGlobal('fetch', fetchMock)

    const result = await register('alice', 'alice@example.com', 'secret123')

    expect(result.detail).toContain('验证码')
    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit]
    expect(url).toBe('/api/auth/register')
    expect(JSON.parse(options.body as string)).toEqual({
      username: 'alice',
      email: 'alice@example.com',
      password: 'secret123',
    })
  })

  it('verifies code and returns auth result', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          user: {
            id: 'u1',
            username: 'alice',
            email: 'alice@example.com',
            nickname: 'Alice',
            color: '#fff',
          },
          token: 'token-3',
        }),
        { status: 201, headers: { 'Content-Type': 'application/json' } },
      ),
    )
    vi.stubGlobal('fetch', fetchMock)

    const result = await verifyRegister('alice@example.com', '123456')

    expect(result.token).toBe('token-3')
    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit]
    expect(url).toBe('/api/auth/register/verify')
    expect(JSON.parse(options.body as string)).toEqual({
      email: 'alice@example.com',
      code: '123456',
    })
  })

  it('throws error detail from response', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: '账号或密码错误' }), {
          status: 401,
          headers: { 'Content-Type': 'application/json' },
        }),
      ),
    )

    await expect(login('alice', 'wrong')).rejects.toThrow('账号或密码错误')
  })
})
