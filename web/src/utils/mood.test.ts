import { describe, expect, it } from 'vitest'
import { computeMoodStats } from './mood'
import type { Comment, Mood } from '../api/types'

const c = (mood: Mood): Comment => ({
  id: mood, authorId: 'u', content: 'x', x: 0, y: 0, mood,
  likeCount: 0, likedByMe: false, createdAt: 0, updatedAt: 0,
})

describe('computeMoodStats', () => {
  it('按 SC-16-1 计算正 6/中 3/负 1 = 60/30/10', () => {
    const list = [
      ...Array.from({ length: 6 }, () => c('positive')),
      ...Array.from({ length: 3 }, () => c('neutral')),
      c('negative'),
    ]
    expect(computeMoodStats(list)).toEqual({
      positive: 60, neutral: 30, negative: 10, total: 10,
    })
  })

  it('空集合返回全 0', () => {
    expect(computeMoodStats([])).toEqual({
      positive: 0, neutral: 0, negative: 0, total: 0,
    })
  })

  it('百分比四舍五入', () => {
    expect(computeMoodStats([c('positive'), c('neutral'), c('negative')])).toEqual({
      positive: 33, neutral: 33, negative: 33, total: 3,
    })
  })
})
