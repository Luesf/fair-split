// Money is integer cents everywhere (ARCHITECTURE.md section 7). Converting to a
// decimal happens only here, and only to display or read what a person typed.

/** Format cents for display, e.g. 1234 -> "$12.34". */
export function formatCents(cents: number, currency: string): string {
  return new Intl.NumberFormat(undefined, { style: 'currency', currency }).format(cents / 100)
}

/**
 * Read an amount typed by a person, without floating point: "12", "12.3", "12.34" or
 * ".5". Returns cents, or null if the text is not a valid non-negative amount.
 */
export function parseCents(text: string): number | null {
  const match = /^(\d*)(?:\.(\d{0,2}))?$/.exec(text.trim())
  if (!match || text.trim() === '' || text.trim() === '.') return null
  const whole = match[1] ?? ''
  const fraction = (match[2] ?? '').padEnd(2, '0')
  const cents = Number(whole || '0') * 100 + Number(fraction)
  return Number.isSafeInteger(cents) ? cents : null
}

/** Cents as plain text for an input field, e.g. 1230 -> "12.30". */
export function centsToInput(cents: number): string {
  const whole = Math.floor(cents / 100)
  const fraction = String(cents % 100).padStart(2, '0')
  return `${String(whole)}.${fraction}`
}
