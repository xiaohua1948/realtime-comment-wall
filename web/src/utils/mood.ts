import type { Comment, Mood } from '../api/types'

export interface MoodStats {
  positive: number
  neutral: number
  negative: number
  total: number
}

/** 按评论集合计算三类情绪的百分比（SC-16-1）。空集合时三类均为 0。 */
export function computeMoodStats(comments: Comment[]): MoodStats {
  const count: Record<Mood, number> = { positive: 0, neutral: 0, negative: 0 }
  for (const c of comments) {
    if (c.mood in count) count[c.mood] += 1
  }
  const total = comments.length
  if (total === 0) {
    return { positive: 0, neutral: 0, negative: 0, total: 0 }
  }
  return {
    positive: Math.round((count.positive / total) * 100),
    neutral: Math.round((count.neutral / total) * 100),
    negative: Math.round((count.negative / total) * 100),
    total,
  }
}
