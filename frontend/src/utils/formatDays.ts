/** "1 day" or "2.5 days", without a sign. */
export const formatDays = (days: number) => `${Math.abs(days)} ${Math.abs(days) === 1 ? 'day' : 'days'}`
