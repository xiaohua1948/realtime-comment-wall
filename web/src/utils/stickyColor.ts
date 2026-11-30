/**
 * 顶部胶带配色（严格对齐参考图）：参考图中胶带是多彩装饰色（蓝/黄/橙/粉紫），
 * 与情绪无关。颜色按 comment.id 确定性分配，保证刷新/重连后稳定。
 * 注意：贴纸底色由 moodColorFor 按情绪决定，与本文件的胶带色相互独立。
 */
export interface StickyColor {
  bg: string
  tape: string
}

// 采样自参考图的胶带色（蓝 / 浅黄 / 橙 / 粉紫等）
export const STICKY_COLORS: StickyColor[] = [
  { bg: '#ffffff', tape: '#9bcdff' }, // 蓝
  { bg: '#ffffff', tape: '#ffe187' }, // 黄
  { bg: '#ffffff', tape: '#f3ddc8' }, // 橙
  { bg: '#ffffff', tape: '#f8bcfc' }, // 粉紫
  { bg: '#ffffff', tape: '#a9c7f0' }, // 浅蓝
  { bg: '#ffffff', tape: '#f8eac6' }, // 奶黄
  { bg: '#ffffff', tape: '#f0a9be' }, // 粉
  { bg: '#ffffff', tape: '#c9e2b8' }, // 浅绿
]

/** 稳定 hash：同一 id 永远得到同一配色（FNV-1a 简化版）。 */
export function stickyColorFor(id: string): StickyColor {
  let hash = 2166136261
  for (let i = 0; i < id.length; i += 1) {
    hash ^= id.charCodeAt(i)
    hash = Math.imul(hash, 16777619)
  }
  return STICKY_COLORS[(hash >>> 0) % STICKY_COLORS.length]
}
