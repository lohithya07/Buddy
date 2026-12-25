// Small formatting helpers shared by the pages.

const inr = new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  minimumFractionDigits: 0,
  maximumFractionDigits: 2,
})

export function formatINR(amount) {
  const value = Number(amount) || 0
  return inr.format(value)
}

/** "2026-12-25" -> "25 Dec" (or "Today" / "Yesterday") */
export function formatDay(isoDate, { relative = true } = {}) {
  const date = parseISODate(isoDate)
  if (relative) {
    const diff = daysBetween(todayISO(), isoDate)
    if (diff === 0) return 'Today'
    if (diff === 1) return 'Yesterday'
  }
  return date.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })
}

export function formatLongDay(isoDate) {
  return parseISODate(isoDate).toLocaleDateString('en-IN', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
  })
}

/** "Today · Fri, 25 Dec" for recent days, "Thu, 24 Dec" otherwise. */
export function dayHeading(isoDate) {
  const relative = formatDay(isoDate)
  if (relative === 'Today' || relative === 'Yesterday') {
    return `${relative} · ${formatLongDay(isoDate)}`
  }
  return formatLongDay(isoDate)
}

export function parseISODate(isoDate) {
  const [y, m, d] = String(isoDate).split('-').map(Number)
  return new Date(y, (m || 1) - 1, d || 1)
}

/** "1 Mar 2027" - for dates where the year matters (goal target dates). */
export function formatFullDate(isoDate) {
  return parseISODate(isoDate).toLocaleDateString('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

export function todayISO() {
  return toISODate(new Date())
}

export function toISODate(date) {
  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

export function daysBetween(fromISO, toISO) {
  const a = parseISODate(fromISO)
  const b = parseISODate(toISO)
  return Math.round((b - a) / 86400000)
}

export function greeting() {
  const hour = new Date().getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 17) return 'Good afternoon'
  return 'Good evening'
}

export function todayLabel() {
  return new Date().toLocaleDateString('en-IN', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  })
}

export function signedINR(amount) {
  const value = Number(amount) || 0
  const sign = value > 0 ? '+' : value < 0 ? '−' : ''
  return `${sign}${formatINR(Math.abs(value))}`
}

export function buildStamp() {
  const iso = typeof __BUILD_TIME__ === 'string' ? __BUILD_TIME__ : new Date().toISOString()
  const d = new Date(iso)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())} UTC`
}
