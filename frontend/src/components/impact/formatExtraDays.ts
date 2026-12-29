export const formatExtraDays = (days: number | null) => (days === null ? '–' : `+${days.toFixed(1)} days`)
