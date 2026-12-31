import { openPicker } from '@/utils/dateInput'

interface NeedFieldsProps {
  /** The day of the departure, as the value of a date field */
  departureDay: string
  neededBy: string
  stockUntil: string
  onNeededByChange: (day: string) => void
  onStockUntilChange: (day: string) => void
}

const inputClass =
  'mt-1 w-full bg-surface-container-lowest border border-outline-variant rounded px-2 py-1 text-xs text-on-surface'

/** A delivery that is needed before the departure is a typing error, mostly of the year. */
export const isNeedPossible = (neededBy: string, departureDay: string) => !neededBy || neededBy >= departureDay

/** Both dates are optional. Without them the effect of a delay is not known. */
export const NeedFields = ({
  departureDay,
  neededBy,
  stockUntil,
  onNeededByChange,
  onStockUntilChange,
}: NeedFieldsProps) => (
  <div className="grid grid-cols-2 gap-2">
    <label className="block text-[11px] text-on-surface-variant">
      Needed by (optional)
      <input
        type="date"
        value={neededBy}
        min={departureDay}
        onClick={openPicker}
        onChange={(event) => onNeededByChange(event.target.value)}
        className={inputClass}
      />
    </label>
    <label className="block text-[11px] text-on-surface-variant">
      Stock lasts until (optional)
      <input
        type="date"
        value={stockUntil}
        onClick={openPicker}
        onChange={(event) => onStockUntilChange(event.target.value)}
        className={inputClass}
      />
    </label>
    {!isNeedPossible(neededBy, departureDay) && (
      <p role="alert" className="col-span-2 text-xs text-[#F85149]">
        Needed by: this day is before the departure. Check the year.
      </p>
    )}
    {stockUntil && stockUntil < departureDay && (
      <p role="status" className="col-span-2 text-xs text-[#d29922]">
        Stock: this day is before the departure, so the stock is already used up when the ship leaves. If that is not
        so, check the year.
      </p>
    )}
  </div>
)
