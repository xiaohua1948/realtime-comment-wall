import { describe, expect, it } from 'vitest'
import { clamp, computeLayout, toVirtual, VIRTUAL_HEIGHT, VIRTUAL_WIDTH } from './coordinate'

describe('coordinate utils', () => {
  it('clamps values into range', () => {
    expect(clamp(5, 0, 10)).toBe(5)
    expect(clamp(-3, 0, 10)).toBe(0)
    expect(clamp(99, 0, 10)).toBe(10)
  })

  it('maps viewport coordinate to virtual coordinate with letterboxing', () => {
    const rect = { left: 100, top: 50, width: 1000, height: 500 }
    const scale = Math.min(1000 / 1920, 500 / 1080)
    const offsetX = (1000 - 1920 * scale) / 2
    const offsetY = (500 - 1080 * scale) / 2

    const point = toVirtual(100 + offsetX + 960 * scale, 50 + offsetY + 540 * scale, rect)

    expect(point.x).toBeCloseTo(960, 5)
    expect(point.y).toBeCloseTo(540, 5)
  })

  it('clamps out-of-canvas clicks', () => {
    const rect = { left: 0, top: 0, width: 1920, height: 1080 }
    const point = toVirtual(-100, 2000, rect)

    expect(point.x).toBe(0)
    expect(point.y).toBe(VIRTUAL_HEIGHT)
    expect(VIRTUAL_WIDTH).toBe(1920)
  })

  it('computeLayout 在不同宽高比下保持等比并居中', () => {
    // 16:9 容器：无黑边
    const exact = computeLayout(1920, 1080)
    expect(exact.scale).toBe(1)
    expect(exact.offsetX).toBe(0)
    expect(exact.offsetY).toBe(0)

    // 超宽容器（高度受限）：左右黑边，上下无黑边
    const wide = computeLayout(2000, 600)
    expect(wide.offsetX).toBeGreaterThan(0)
    expect(wide.offsetY).toBeCloseTo(0, 5)

    // 高窄容器（宽度受限）：上下黑边，左右无黑边
    const tall = computeLayout(800, 900)
    expect(tall.offsetY).toBeGreaterThan(0)
    expect(tall.offsetX).toBeCloseTo(0, 5)
  })
})
