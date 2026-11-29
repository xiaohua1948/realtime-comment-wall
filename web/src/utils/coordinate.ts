export const VIRTUAL_WIDTH = 1920
export const VIRTUAL_HEIGHT = 1080

export interface Point {
  x: number
  y: number
}

export function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value))
}

/**
 * 将浏览器视口坐标转换为 1920x1080 虚拟画布坐标。
 * rect 为画布容器的 getBoundingClientRect() 结果。
 */
export function toVirtual(
  clientX: number,
  clientY: number,
  rect: { left: number; top: number; width: number; height: number },
): Point {
  const scale = Math.min(rect.width / VIRTUAL_WIDTH, rect.height / VIRTUAL_HEIGHT)
  const offsetX = (rect.width - VIRTUAL_WIDTH * scale) / 2
  const offsetY = (rect.height - VIRTUAL_HEIGHT * scale) / 2

  return {
    x: clamp((clientX - rect.left - offsetX) / scale, 0, VIRTUAL_WIDTH),
    y: clamp((clientY - rect.top - offsetY) / scale, 0, VIRTUAL_HEIGHT),
  }
}
