/**
 * 便签颜色按情绪语义着色：正面绿、负面红、中性浅灰。
 * 颜色在发布时由文字内容分析确定的 comment.mood 决定（编辑后重算），
 * 因此贴纸颜色会随文字内容自动变化。
 */
import type { Mood } from '../api/types'
import type { StickyColor } from './stickyColor'

export const MOOD_COLORS: Record<Mood, StickyColor> = {
  // 柔和薄荷绿底 + 饱和绿胶带，保证深色文字可读
  positive: { bg: '#d9f0e3', tape: '#56c47a' },
  // 柔和粉红底 + 饱和红胶带
  negative: { bg: '#ffdce3', tape: '#f0557a' },
  // 浅灰底 + 灰胶带
  neutral: { bg: '#e9ecef', tape: '#aeb5bd' },
}

/** 未知/脏 mood 一律兜底为中性，避免贴纸无色。 */
export function moodColorFor(mood: Mood | string | undefined): StickyColor {
  return MOOD_COLORS[mood as Mood] ?? MOOD_COLORS.neutral
}
