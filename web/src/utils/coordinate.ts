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
export interface ViewportLayout {
  scale: number
  offsetX: number
  offsetY: number
}

/** 计算 1920x1080 虚拟画布在给定容器中的等比缩放与居中偏移。 */
export function computeLayout(width: number, height: number): ViewportLayout {
  const scale = Math.min(width / VIRTUAL_WIDTH, height / VIRTUAL_HEIGHT)
  return {
    scale,
    offsetX: (width - VIRTUAL_WIDTH * scale) / 2,
    offsetY: (height - VIRTUAL_HEIGHT * scale) / 2,
  }
}

export function toVirtual(
  clientX: number,
  clientY: number,
  rect: { left: number; top: number; width: number; height: number },
): Point {
  const { scale, offsetX, offsetY } = computeLayout(rect.width, rect.height)

  return {
    x: clamp((clientX - rect.left - offsetX) / scale, 0, VIRTUAL_WIDTH),
    y: clamp((clientY - rect.top - offsetY) / scale, 0, VIRTUAL_HEIGHT),
  }
}
