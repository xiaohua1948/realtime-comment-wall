import { describe, expect, it } from 'vitest'
import { STICKY_COLORS, stickyColorFor } from './stickyColor'

describe('stickyColorFor（胶带多彩装饰色，按 id 确定性分配）', () => {
  it('同一 id 始终返回同一配色（刷新/重连稳定）', () => {
    expect(stickyColorFor('abc-123')).toEqual(stickyColorFor('abc-123'))
  })

  it('不同 id 能覆盖到多种胶带色', () => {
    const used = new Set<string>()
    for (let i = 0; i < 200; i += 1) used.add(stickyColorFor(`comment-${i}`).tape)
    expect(used.size).toBeGreaterThan(3)
  })

  it('返回值都来自参考图色板', () => {
    const tapes = new Set(STICKY_COLORS.map((c) => c.tape))
    for (let i = 0; i < 50; i += 1) {
      expect(tapes.has(stickyColorFor(`x${i}`).tape)).toBe(true)
    }
  })
})
