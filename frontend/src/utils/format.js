export const money = (n) =>
  `$${Number(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`

export const shortDate = (iso) =>
  new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })

export const label = (text) => text.replaceAll('_', ' ')

// Money is compared in whole cents, so 0.1 + 0.2 never causes a false mismatch
export const toCents = (n) => Math.round(Number(n || 0) * 100)

export const FEE_RATE = 0.08
// For display only: the server calculates the real fee
export const feeOf = (amount) => Math.round(Number(amount) * FEE_RATE * 100) / 100
export const dateTime = (iso) =>
  new Date(iso).toLocaleString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })
export const isPast = (iso) => new Date(iso) <= new Date()
