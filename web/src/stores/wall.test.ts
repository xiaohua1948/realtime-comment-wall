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
})
