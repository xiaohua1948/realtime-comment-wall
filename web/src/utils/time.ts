/**
 * 时间格式化。
 * 后端 created_at / updated_at 均为秒级 Unix 时间戳（int(time.time())），
 * 而 JS 的 Date 构造器接收毫秒，因此这里统一 *1000，避免显示成 1970 年。
 */
export function formatDateTime(seconds: number): string {
  const d = new Date(seconds * 1000)
  if (Number.isNaN(d.getTime())) return ''
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}
