import { describe, expect, it } from 'vitest'
import { MOOD_COLORS, moodColorFor } from './moodColor'

describe('moodColorFor（按情绪着色：正面绿 / 负面红 / 中性浅灰）', () => {
  it('三类情绪映射到不同颜色', () => {
    expect(moodColorFor('positive')).toEqual(MOOD_COLORS.positive)
    expect(moodColorFor('negative')).toEqual(MOOD_COLORS.negative)
    expect(moodColorFor('neutral')).toEqual(MOOD_COLORS.neutral)
    const bg = [MOOD_COLORS.positive.bg, MOOD_COLORS.negative.bg, MOOD_COLORS.neutral.bg]
    expect(new Set(bg).size).toBe(3)
  })

  it('正面为绿、负面为红、中性为浅灰（按 G/R 通道与灰度判定）', () => {
    const p = MOOD_COLORS.positive.bg
    const n = MOOD_COLORS.negative.bg
    const u = MOOD_COLORS.neutral.bg
    const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16))
    const [pr, pg] = rgb(p)
    const [nr, ng] = rgb(n)
    const [ur, ug, ub] = rgb(u)
    expect(pg).toBeGreaterThan(pr) // 绿底：G > R
    expect(nr).toBeGreaterThan(ng) // 红底：R > G
    expect(Math.max(ur, ug, ub) - Math.min(ur, ug, ub)).toBeLessThan(8) // 中性灰：通道接近
  })

  it('未知或缺失 mood 兜底为中性', () => {
    expect(moodColorFor('weird')).toEqual(MOOD_COLORS.neutral)
    expect(moodColorFor(undefined)).toEqual(MOOD_COLORS.neutral)
  })
})
