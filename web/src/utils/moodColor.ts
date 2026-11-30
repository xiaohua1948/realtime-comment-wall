/**
 * 便签底色按情绪语义着色：正面绿 / 负面粉红 / 中性白。
 * 颜色由发布时按文字内容分析得到的 comment.mood 决定（编辑后重算），
 * 因此贴纸颜色随文字内容自动变化。
 * 注意：顶部胶带是多彩装饰色，与情绪无关，由 stickyColorFor(id) 负责。
 */
import type { Mood } from '../api/types'

export const MOOD_BG: Record<Mood, string> = {
  positive: '#e1fae1', // 浅绿（采样自参考图）
  negative: '#ffe6eb', // 浅粉红（采样自参考图）
  neutral: '#ffffff',  // 纯白（采样自参考图）
}

/** 未知/脏 mood 一律兜底为中性白，避免贴纸无色。 */
export function moodBgFor(mood: Mood | string | undefined): string {
  return MOOD_BG[mood as Mood] ?? MOOD_BG.neutral
}
