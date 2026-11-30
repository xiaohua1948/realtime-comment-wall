import { describe, expect, it } from 'vitest'
import { STICKY_COLORS, stickyColorFor } from './stickyColor'

describe('stickyColorFor', () => {
  it('同一 id 始终返回同一配色（刷新/重连稳定）', () => {
    expect(stickyColorFor('abc-123')).toEqual(stickyColorFor('abc-123'))
  })

  it('不同 id 能覆盖到多种便签色', () => {
    const used = new Set<string>()
    for (let i = 0; i < 200; i += 1) used.add(stickyColorFor(`comment-${i}`).bg)
    expect(used.size).toBeGreaterThan(3)
  })

  it('返回值都来自原型色板', () => {
    const backgrounds = new Set(STICKY_COLORS.map((c) => c.bg))
    for (let i = 0; i < 50; i += 1) {
      expect(backgrounds.has(stickyColorFor(`x${i}`).bg)).toBe(true)
    }
  })
})
