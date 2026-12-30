// There are no user accounts yet. The browser remembers the name between decisions and saved scenarios.
const NAME_KEY = 'crisispilot.decidedBy'

export const readDecidedBy = () => localStorage.getItem(NAME_KEY) ?? ''

export const saveDecidedBy = (name: string) => localStorage.setItem(NAME_KEY, name)
