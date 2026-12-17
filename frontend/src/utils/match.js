// Which of a project's required skills the person already has (letter case ignored)
export function skillOverlap(required, mine) {
  const have = new Set(mine.map((s) => s.toLowerCase()))
  const matched = required.filter((s) => have.has(s.toLowerCase()))
  return { matched, total: required.length }
}
