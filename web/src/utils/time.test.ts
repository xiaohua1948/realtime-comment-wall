import { describe, expect, it } from 'vitest'
import { formatDateTime } from './time'

describe('formatDateTime（秒级时间戳 → 本地日期时间）', () => {
  it('把秒级时间戳显示为正确的年份，而不是 1970 年', () => {
    // 2025-06-15 附近的秒级时间戳；若误当成毫秒会显示成 1970 年
    const seconds = 1_750_000_000
    const result = formatDateTime(seconds)
    expect(result).toMatch(/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/)
    expect(result.startsWith('1970-')).toBe(false)
  })

  it('月/日/时/分按本地时区补零', () => {
    const seconds = 1_750_000_000
    const d = new Date(seconds * 1000)
    const pad = (n: number) => String(n).padStart(2, '0')
    const expected = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
    expect(formatDateTime(seconds)).toBe(expected)
  })

  it('非法时间戳返回空字符串', () => {
    expect(formatDateTime(Number.NaN)).toBe('')
  })
})
