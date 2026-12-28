// This week in your local time: Monday 00:00 up to the next Monday 00:00.
// It counts calendar days, not hours, because a week in which the clocks
// change is 167 or 169 hours long.
export function currentWeek(now = new Date()) {
  const year = now.getFullYear()
  const month = now.getMonth()
  const monday = now.getDate() - ((now.getDay() + 6) % 7)
  return {
    start: new Date(year, month, monday).toISOString(),
    end: new Date(year, month, monday + 7).toISOString(),
  }
}
