import { io, type Socket } from 'socket.io-client'
import type { Ack, Comment, User } from './types'

let socket: Socket | null = null

export interface WallSocketHandlers {
  onState: (payload: {
    comments: Comment[]
    onlineUsers: User[]
    viewerId: string
    users: Record<string, User>
  }) => void
  onPresence: (users: User[]) => void
  onCreated: (comment: Comment) => void
  onUpdated: (comment: Comment) => void
  onMoving: (payload: { id: string; x: number; y: number }) => void
  onMoved: (payload: { id: string; x: number; y: number }) => void
  onLiked: (payload: { id: string; likeCount: number; likedByMe: boolean }) => void
  onReorganized: (payload: { comments: { id: string; x: number; y: number }[] }) => void
  onUserUpdated: (user: User) => void
  onConnected: () => void
  onDisconnect: () => void
  onConnectError: (message: string) => void
  onAuthExpired: () => void
}

/** 建立连接（携带 token 握手鉴权），注册所有服务端事件。 */
export function connectSocket(handlers: WallSocketHandlers): Socket {
  if (socket?.connected) return socket

  const token = localStorage.getItem('wall-token') || ''
  socket = io({
    auth: { token },
    transports: ['websocket', 'polling'],
    reconnection: true,
    reconnectionAttempts: Infinity,
    reconnectionDelay: 1000,
    reconnectionDelayMax: 5000,
  })

  // connect 在首次连接与每次重连成功后都会触发；
  // 服务端在 connect 时自动下发 wall:state，因此重连会自动回填且整体替换（幂等）。
  socket.on('connect', handlers.onConnected)
  socket.on('wall:state', handlers.onState)
  socket.on('presence:update', (p: { users: User[] }) => handlers.onPresence(p.users))
  socket.on('comment:created', handlers.onCreated)
  socket.on('comment:updated', handlers.onUpdated)
  socket.on('comment:moving', handlers.onMoving)
  socket.on('comment:moved', handlers.onMoved)
  socket.on('comment:liked', handlers.onLiked)
  socket.on('wall:reorganized', handlers.onReorganized)
  socket.on('user:profile-updated', (p: { user: User }) => handlers.onUserUpdated(p.user))
  socket.on('disconnect', handlers.onDisconnect)
  socket.on('connect_error', (err: Error) => handlers.onConnectError(err.message))
  socket.on('auth:expired', handlers.onAuthExpired)
  return socket
}

export function disconnectSocket(): void {
  socket?.disconnect()
  socket = null
}

/** 统一 emit + ack Promise 封装。 */
function emitWithAck(event: string, payload: object): Promise<Ack> {
  return new Promise((resolve) => {
    if (!socket?.connected) {
      resolve({ ok: false, error: '连接不可用' })
      return
    }
    socket.emit(event, payload, (res: Ack) => resolve(res))
  })
}

export function createComment(content: string, x: number, y: number) {
  return emitWithAck('comment:create', { content, x, y })
}

export function updateComment(id: string, content: string) {
  return emitWithAck('comment:update', { id, content })
}

export function moveComment(id: string, x: number, y: number) {
  return emitWithAck('comment:move', { id, x, y })
}

/** 拖动过程广播，无 ack。 */
export function movingComment(id: string, x: number, y: number): void {
  socket?.emit('comment:moving', { id, x, y })
}

export function likeComment(id: string, liked: boolean) {
  return emitWithAck('comment:like', { id, liked })
}

export function organizeAuto() {
  return new Promise<Ack>((resolve) => {
    if (!socket?.connected) {
      resolve({ ok: false, error: '连接不可用' })
      return
    }
    socket.emit('organize:auto', (res: Ack) => resolve(res))
  })
}
