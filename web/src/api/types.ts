export type Mood = 'positive' | 'neutral' | 'negative'

export interface User {
  id: string
  username: string
  nickname: string
  color: string
  avatarUrl: string
  bio: string
}

export interface Comment {
  id: string
  authorId: string
  content: string
  x: number
  y: number
  mood: Mood
  likeCount: number
  likedByMe: boolean
  createdAt: number
  updatedAt: number
}

export type Mode = 'create' | 'move' | 'like'

export interface Ack {
  ok: boolean
  data?: unknown
  error?: string
}
