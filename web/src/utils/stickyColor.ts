/**
 * 便签配色（严格对齐 Figma 原型）：参考图中贴纸为多彩马卡龙色，
 * 与情绪并非一一对应。颜色按 comment.id 确定性分配，保证刷新/重连后稳定。
 */
export interface StickyColor {
  bg: string
  tape: string
}

// 取自原型的 8 组柔和便签色 + 斜贴胶带色
export const STICKY_COLORS: StickyColor[] = [
  { bg: '#f4d9ef', tape: '#f2d06b' }, // 粉紫
  { bg: '#d9f0e3', tape: '#8ec5e8' }, // 薄荷绿
  { bg: '#fbdde3', tape: '#f6c56a' }, // 粉红
  { bg: '#ecddf8', tape: '#f4cd8a' }, // 淡紫
  { bg: '#fde7cf', tape: '#f0a9be' }, // 橙黄
  { bg: '#d9e9f8', tape: '#f2d06b' }, // 浅蓝
  { bg: '#f7e6b8', tape: '#e79cb4' }, // 奶黄
  { bg: '#e2f0d9', tape: '#a9b8ea' }, // 嫩绿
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
