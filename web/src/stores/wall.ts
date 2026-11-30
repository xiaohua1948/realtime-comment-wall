import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import * as socketApi from '../api/socket'
import type { Comment, Mode, User } from '../api/types'

export const useWallStore = defineStore('wall', () => {
  const comments = ref<Comment[]>([])
  const onlineUsers = ref<User[]>([])
  const userProfiles = ref<Record<string, User>>({})
  const viewerId = ref('')
  const mode = ref<Mode>('create')
  const connected = ref(false)
  const reconnecting = ref(false)
  const authExpired = ref(false)
  const organizing = ref(false)
  const lastUpdatedAt = ref(0)
  /** 智能整理为临时视图：organized=true 时显示情绪占比条；rawLayout 保存快照原始坐标用于还原 */
  const organized = ref(false)
  const rawLayout = ref<Record<string, { x: number; y: number }>>({})

  const myComments = computed(() => comments.value.filter((c) => c.authorId === viewerId.value))
  const totalCount = computed(() => comments.value.length)
  /**
   * dock 栏展示的全部成员：所有发过评论的人（作者离线也保留）+ 当前在线用户，
   * 按 id 去重。资料优先取 userProfiles 快照，缺失时用在线列表或占位对象。
   */
  const allMembers = computed<User[]>(() => {
    const map = new Map<string, User>()
    // 排除当前用户：dock 底部已固定显示本人头像，避免重复
    for (const c of comments.value) {
      if (c.authorId === viewerId.value || map.has(c.authorId)) continue
      const p = userProfiles.value[c.authorId]
      map.set(c.authorId, p ?? {
        id: c.authorId, username: '', nickname: c.authorId.slice(0, 6),
        color: '#9aa0aa', avatarUrl: '', bio: '',
      })
    }
    for (const u of onlineUsers.value) {
      if (u.id !== viewerId.value && !map.has(u.id)) map.set(u.id, u)
    }
    return [...map.values()]
  })
  const onlineIdSet = computed(() => new Set(onlineUsers.value.map((u) => u.id)))
  /** UI 连接状态：online / reconnecting / offline */
  const connectionStatus = computed(() =>
    connected.value ? 'online' : (reconnecting.value ? 'reconnecting' : 'offline')
  )

  function upsert(comment: Comment) {
    const idx = comments.value.findIndex((c) => c.id === comment.id)
    if (idx >= 0) comments.value[idx] = comment
    else comments.value.push(comment)
    lastUpdatedAt.value = Date.now()
  }

  function setPosition(id: string, x: number, y: number) {
    const comment = comments.value.find((c) => c.id === id)
    if (comment) {
      comment.x = x
      comment.y = y
    }
  }

  /** 连接评论墙，注册全部实时事件。 */
  function connect() {
    socketApi.connectSocket({
      onState: ({ comments: list, onlineUsers: online, viewerId: vid, users }) => {
        comments.value = list
        onlineUsers.value = online
        viewerId.value = vid
        // 快照的用户资料表：离线作者贴纸仍能正确渲染头像/昵称（SC-20-4）
        userProfiles.value = { ...(users || {}) }
        // 快照是数据库的原始布局：记录坐标用于还原，并退出整理视图。
        // 首次连接与每次重连都会触发，因此刷新/重进自然恢复原布局。
        const raw: Record<string, { x: number; y: number }> = {}
        for (const c of list) raw[c.id] = { x: c.x, y: c.y }
        rawLayout.value = raw
        organized.value = false
        connected.value = true
      },
      onPresence: (users) => { onlineUsers.value = users },
      onCreated: upsert,
      onUpdated: upsert,
      onMoving: ({ id, x, y }) => setPosition(id, x, y),
      onMoved: ({ id, x, y }) => setPosition(id, x, y),
      onLiked: ({ id, likeCount, likedByMe }) => {
        const comment = comments.value.find((c) => c.id === id)
        if (comment) {
          comment.likeCount = likeCount
          comment.likedByMe = likedByMe
        }
      },
      onReorganized: ({ comments: moved }) => {
        // 临时按情绪聚类展示（服务端只算不落库），逐条应用统一坐标（SC-17-1 双端一致）
        for (const m of moved) setPosition(m.id, m.x, m.y)
        organized.value = true
        lastUpdatedAt.value = Date.now()
      },
      onUserUpdated: (updated) => {
        // 广播携带最新资料：更新资料表缓存与在线列表对应的用户（SC-20-3）
        userProfiles.value = { ...userProfiles.value, [updated.id]: updated }
        const idx = onlineUsers.value.findIndex((u) => u.id === updated.id)
        if (idx >= 0) onlineUsers.value[idx] = updated
      },
      // 首次连接与重连成功都会触发：重连时服务端自动下发 wall:state 全量快照，
      // onState 整体替换 comments，天然幂等，不产生重复数据（SC-14-1）。
      onConnected: () => {
        connected.value = true
        reconnecting.value = false
      },
      onDisconnect: () => {
        connected.value = false
        reconnecting.value = true  // socket.io 将自动重连
      },
      onConnectError: () => {
        connected.value = false
      },
      onAuthExpired: () => {
        authExpired.value = true
        connected.value = false
        reconnecting.value = false
      },
    })
  }

  function disconnect() {
    socketApi.disconnectSocket()
    connected.value = false
    reconnecting.value = false
    comments.value = []
    onlineUsers.value = []
    organized.value = false
    rawLayout.value = {}
  }

  /** 退出智能整理临时视图，把贴纸坐标还原为快照里的原始布局。 */
  function restoreLayout() {
    for (const c of comments.value) {
      const raw = rawLayout.value[c.id]
      if (raw) {
        c.x = raw.x
        c.y = raw.y
      }
    }
    organized.value = false
  }

  function setMode(next: Mode) {
    mode.value = next
  }

  /** 新增：乐观插入临时贴纸，ack 失败则回滚。 */
  async function addComment(content: string, x: number, y: number): Promise<string | null> {
    const tempId = `temp-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`
    const optimistic: Comment = {
      id: tempId, authorId: viewerId.value, content, x, y,
      mood: 'neutral', likeCount: 0, likedByMe: false,
      // 与后端契约统一为秒级时间戳（显示时前端 *1000）
      createdAt: Math.floor(Date.now() / 1000), updatedAt: Math.floor(Date.now() / 1000),
    }
    comments.value.push(optimistic)

    const res = await socketApi.createComment(content, x, y)
    if (!res.ok || !res.data) {
      comments.value = comments.value.filter((c) => c.id !== tempId)
      return res.error || '发布失败'
    }
    // 用服务端返回的真实贴纸替换临时项
    comments.value = comments.value.filter((c) => c.id !== tempId)
    upsert(res.data as Comment)
    return null
  }

  /** 编辑：乐观更新，ack 失败回滚到旧内容。 */
  async function editComment(id: string, content: string): Promise<string | null> {
    const target = comments.value.find((c) => c.id === id)
    if (!target) return '贴纸不存在'
    const oldContent = target.content
    target.content = content

    const res = await socketApi.updateComment(id, content)
    if (!res.ok) {
      target.content = oldContent
      return res.error || '编辑失败'
    }
    return null
  }

  /** 移动落库：乐观保留位置，ack 失败回滚。 */
  async function moveComment(id: string, x: number, y: number): Promise<string | null> {
    const target = comments.value.find((c) => c.id === id)
    if (!target) return null
    const oldX = target.x
    const oldY = target.y

    const res = await socketApi.moveComment(id, x, y)
    if (!res.ok) {
      target.x = oldX
      target.y = oldY
      return res.error || '移动失败'
    }
    return null
  }

  function movingComment(id: string, x: number, y: number) {
    setPosition(id, x, y)
    socketApi.movingComment(id, x, y)
  }

  /** 点赞：乐观切换，ack 失败回滚。 */
  async function toggleLike(id: string): Promise<string | null> {
    const target = comments.value.find((c) => c.id === id)
    if (!target) return null
    const wasLiked = target.likedByMe
    const oldCount = target.likeCount

    target.likedByMe = !wasLiked
    target.likeCount += wasLiked ? -1 : 1

    const res = await socketApi.likeComment(id, !wasLiked)
    if (!res.ok) {
      target.likedByMe = wasLiked
      target.likeCount = oldCount
      return res.error || '点赞失败'
    }
    return null
  }

  /** 智能整理：请求服务端按情绪聚类，广播统一坐标（SC-17-1）。 */
  async function organize(): Promise<string | null> {
    if (organizing.value) return null
    organizing.value = true
    try {
      const res = await socketApi.organizeAuto()
      return res.ok ? null : (res.error || '整理失败')
    } finally {
      organizing.value = false
    }
  }

  return {
    comments, onlineUsers, userProfiles, viewerId, mode, connected, reconnecting, authExpired,
    organizing, lastUpdatedAt, connectionStatus, myComments, totalCount, allMembers, onlineIdSet,
    organized, rawLayout,
    connect, disconnect, setMode,
    addComment, editComment, moveComment, movingComment, toggleLike, organize, restoreLayout,
  }
})
