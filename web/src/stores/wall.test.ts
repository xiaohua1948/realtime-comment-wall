import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

const api = vi.hoisted(() => ({
  connectSocket: vi.fn(),
  disconnectSocket: vi.fn(),
  createComment: vi.fn(),
  updateComment: vi.fn(),
  moveComment: vi.fn(),
  movingComment: vi.fn(),
  likeComment: vi.fn(),
  organizeAuto: vi.fn(),
}))

vi.mock('../api/socket', () => api)

import { useWallStore } from './wall'

const comment = (over: Partial<{
  id: string; authorId: string; content: string; x: number; y: number; likeCount: number; likedByMe: boolean
}> = {}) => ({
  id: over.id || 'c1', authorId: over.authorId || 'u1', content: over.content || '你好',
  x: over.x ?? 100, y: over.y ?? 200, mood: 'neutral' as const,
  likeCount: over.likeCount ?? 0, likedByMe: over.likedByMe ?? false,
  createdAt: 1, updatedAt: 1,
})

describe('wall store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
  })

  it('onState 填充评论、在线用户与 viewerId', () => {
    const store = useWallStore()
    let onState!: (p: any) => void
    api.connectSocket.mockImplementation((h) => { onState = h.onState })

    store.connect()
    onState({ comments: [comment()], onlineUsers: [{ id: 'u1' }], viewerId: 'u1' })

    expect(store.comments).toHaveLength(1)
    expect(store.viewerId).toBe('u1')
    expect(store.connected).toBe(true)
  })

  it('addComment 成功后用服务端贴纸替换临时项', async () => {
    const store = useWallStore()
    store.viewerId = 'u1'
    const saved = comment({ id: 'real' })
    api.createComment.mockResolvedValue({ ok: true, data: saved })

    const error = await store.addComment('新评论', 50, 60)

    expect(error).toBeNull()
    expect(store.comments).toHaveLength(1)
    expect(store.comments[0].id).toBe('real')
  })

  it('addComment 失败回滚临时项', async () => {
    const store = useWallStore()
    api.createComment.mockResolvedValue({ ok: false, error: '服务异常' })

    const error = await store.addComment('新评论', 50, 60)

    expect(error).toBe('服务异常')
    expect(store.comments).toHaveLength(0)
  })

  it('editComment 失败回滚旧内容', async () => {
    const store = useWallStore()
    store.comments.push(comment({ content: '原文' }))
    api.updateComment.mockResolvedValue({ ok: false, error: '无权编辑' })

    const error = await store.editComment('c1', '篡改')

    expect(error).toBe('无权编辑')
    expect(store.comments[0].content).toBe('原文')
  })

  it('toggleLike 乐观更新并在失败时回滚', async () => {
    const store = useWallStore()
    store.comments.push(comment({ likeCount: 2, likedByMe: false }))
    api.likeComment.mockResolvedValue({ ok: false, error: '不可自赞' })

    const error = await store.toggleLike('c1')

    expect(error).toBe('不可自赞')
    expect(store.comments[0].likedByMe).toBe(false)
    expect(store.comments[0].likeCount).toBe(2)
  })

  it('setMode 切换模式', () => {
    const store = useWallStore()
    store.setMode('like')
    expect(store.mode).toBe('like')
  })

  it('断线进入 reconnecting，重连成功后 snapshot 整体替换（幂等不重复）', () => {
    const store = useWallStore()
    const h: Record<string, (...args: any[]) => void> = {}
    api.connectSocket.mockImplementation((handlers) => Object.assign(h, handlers))

    store.connect()
    h.onState({ comments: [comment({ id: 'c1' })], onlineUsers: [], viewerId: 'u1' })
    expect(store.comments).toHaveLength(1)
    expect(store.connectionStatus).toBe('online')

    // 断线 -> reconnecting
    h.onDisconnect()
    expect(store.connectionStatus).toBe('reconnecting')

    // 重连成功：服务端下发快照整体替换，即使含同一贴纸也不重复
    h.onConnected()
    h.onState({ comments: [comment({ id: 'c1' }), comment({ id: 'c2' })], onlineUsers: [], viewerId: 'u1' })
    expect(store.connectionStatus).toBe('online')
    expect(store.comments).toHaveLength(2)
    expect(store.comments.map((c: any) => c.id)).toEqual(['c1', 'c2'])
  })

  it('auth:expired 置位 authExpired 并停止重连状态', () => {
    const store = useWallStore()
    const h: Record<string, (...args: any[]) => void> = {}
    api.connectSocket.mockImplementation((handlers) => Object.assign(h, handlers))

    store.connect()
    h.onAuthExpired()
    expect(store.authExpired).toBe(true)
    expect(store.connected).toBe(false)
    expect(store.reconnecting).toBe(false)
    expect(store.connectionStatus).toBe('offline')
  })

  it('wall:reorganized 临时应用坐标并进入整理视图（不落库）', () => {
    const store = useWallStore()
    const h: Record<string, (...args: any[]) => void> = {}
    api.connectSocket.mockImplementation((handlers) => Object.assign(h, handlers))

    store.connect()
    h.onState({ comments: [comment({ id: 'c1', x: 100, y: 200 })], onlineUsers: [], viewerId: 'u1' })
    expect(store.organized).toBe(false)

    h.onReorganized({ comments: [{ id: 'c1', x: 500, y: 600 }] })
    expect(store.comments[0].x).toBe(500)
    expect(store.comments[0].y).toBe(600)
    expect(store.organized).toBe(true)
  })

  it('restoreLayout 还原为快照原始坐标并退出整理视图', () => {
    const store = useWallStore()
    const h: Record<string, (...args: any[]) => void> = {}
    api.connectSocket.mockImplementation((handlers) => Object.assign(h, handlers))

    store.connect()
    h.onState({ comments: [comment({ id: 'c1', x: 100, y: 200 })], onlineUsers: [], viewerId: 'u1' })
    h.onReorganized({ comments: [{ id: 'c1', x: 500, y: 600 }] })
    expect(store.organized).toBe(true)

    store.restoreLayout()
    expect(store.comments[0].x).toBe(100)
    expect(store.comments[0].y).toBe(200)
    expect(store.organized).toBe(false)
  })

  it('重连快照恢复原始布局（刷新后不再显示整理视图）', () => {
    const store = useWallStore()
    const h: Record<string, (...args: any[]) => void> = {}
    api.connectSocket.mockImplementation((handlers) => Object.assign(h, handlers))

    store.connect()
    h.onState({ comments: [comment({ id: 'c1', x: 100, y: 200 })], onlineUsers: [], viewerId: 'u1' })
    h.onReorganized({ comments: [{ id: 'c1', x: 500, y: 600 }] })
    expect(store.organized).toBe(true)

    // 重连后服务端下发原始坐标快照
    h.onState({ comments: [comment({ id: 'c1', x: 100, y: 200 })], onlineUsers: [], viewerId: 'u1' })
    expect(store.comments[0].x).toBe(100)
    expect(store.organized).toBe(false)
  })

  it('organize 成功后重置 organizing 状态，失败返回错误', async () => {
    const store = useWallStore()
    api.organizeAuto.mockResolvedValueOnce({ ok: true })
    expect(await store.organize()).toBeNull()
    expect(store.organizing).toBe(false)

    api.organizeAuto.mockResolvedValueOnce({ ok: false, error: '整理失败' })
    expect(await store.organize()).toBe('整理失败')
    expect(store.organizing).toBe(false)
  })

  it('organize 进行中重复调用直接返回 null（防抖）', async () => {
    const store = useWallStore()
    let resolve!: (v: any) => void
    api.organizeAuto.mockImplementation(() => new Promise((r) => { resolve = r }))

    const first = store.organize()
    expect(store.organizing).toBe(true)
    expect(await store.organize()).toBeNull()
    expect(api.organizeAuto).toHaveBeenCalledTimes(1)

    resolve({ ok: true })
    await first
    expect(store.organizing).toBe(false)
  })

  it('onState 的 users 资料表填充 userProfiles（离线作者可渲染）', () => {
    const store = useWallStore()
    let onState!: (p: any) => void
    api.connectSocket.mockImplementation((h) => { onState = h.onState })

    store.connect()
    const offlineAuthor = { id: 'offline', nickname: '离线作者', color: '#f00', avatarUrl: '/a.webp', bio: '' }
    onState({
      comments: [comment({ id: 'c1' })],
      onlineUsers: [],
      viewerId: 'u1',
      users: { offline: offlineAuthor },
    })

    expect(store.userProfiles['offline']).toEqual(offlineAuthor)
  })

  it('onUserUpdated 更新资料表与在线列表对应项', () => {
    const store = useWallStore()
    const h: Record<string, (...args: any[]) => void> = {}
    api.connectSocket.mockImplementation((handlers) => Object.assign(h, handlers))

    store.connect()
    const oldUser = { id: 'u1', nickname: '旧', color: '#fff', avatarUrl: '', bio: '' }
    h.onState({ comments: [], onlineUsers: [oldUser], viewerId: 'u1', users: { u1: oldUser } })

    const updated = { ...oldUser, nickname: '新', avatarUrl: '/new.webp', bio: '签名' }
    h.onUserUpdated(updated)

    expect(store.userProfiles['u1'].nickname).toBe('新')
    expect(store.userProfiles['u1'].avatarUrl).toBe('/new.webp')
    expect(store.onlineUsers[0].nickname).toBe('新')
  })
})
