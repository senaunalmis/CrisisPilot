interface NeedFieldsProps {
  neededBy: string
  stockUntil: string
  onNeededByChange: (day: string) => void
  onStockUntilChange: (day: string) => void
}

const inputClass =
  'mt-1 w-full bg-surface-container-lowest border border-outline-variant rounded px-2 py-1 text-xs text-on-surface'

/** Both dates are optional. Without them the effect of a delay is not known. */
export const NeedFields = ({ neededBy, stockUntil, onNeededByChange, onStockUntilChange }: NeedFieldsProps) => (
  <div className="grid grid-cols-2 gap-2">
    <label className="block text-[11px] text-on-surface-variant">
      Needed by (optional)
      <input
        type="date"
        value={neededBy}
        onChange={(event) => onNeededByChange(event.target.value)}
        className={inputClass}
      />
    </label>
    <label className="block text-[11px] text-on-surface-variant">
      Stock lasts until (optional)
      <input
        type="date"
        value={stockUntil}
        onChange={(event) => onStockUntilChange(event.target.value)}
        className={inputClass}
      />
    </label>
  </div>
)
