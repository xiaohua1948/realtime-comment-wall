import { describe, expect, it } from 'vitest'
import { MOOD_BG, moodBgFor } from './moodColor'

describe('moodBgFor（贴纸底色按情绪着色：正面绿 / 负面粉红 / 中性白）', () => {
  it('三类情绪映射到参考图采样色', () => {
    expect(moodBgFor('positive')).toBe('#e1fae1')
    expect(moodBgFor('negative')).toBe('#ffe6eb')
    expect(moodBgFor('neutral')).toBe('#ffffff')
    expect(new Set(Object.values(MOOD_BG)).size).toBe(3)
  })

  it('正面偏绿、负面偏粉红、中性为纯白', () => {
    const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16))
    const [pr, pg, pb] = rgb(MOOD_BG.positive)
    const [nr, ng, nb] = rgb(MOOD_BG.negative)
    expect(pg).toBeGreaterThan(pr) // 绿底 G > R
    expect(pg).toBeGreaterThan(pb) // 绿底 G > B
    expect(nr).toBeGreaterThan(ng) // 粉底 R > G
    expect(nb).toBeGreaterThan(ng) // 粉底 B > G
    expect(MOOD_BG.neutral).toBe('#ffffff')
  })

  it('未知或缺失 mood 兜底为中性白', () => {
    expect(moodBgFor('weird')).toBe('#ffffff')
    expect(moodBgFor(undefined)).toBe('#ffffff')
  })
})
