import { Icon } from './Icon'

interface IncompleteNoticeProps {
  /** What still has to be built before this part works. */
  missing: string
}

/** Marks a part of the interface that is planned but not finished yet. */
export const IncompleteNotice = ({ missing }: IncompleteNoticeProps) => {
  return (
    <div
      role="note"
      className="border border-dashed border-[#d29922] bg-[#d29922]/10 rounded p-3 flex items-start gap-2"
    >
      <Icon name="construction" className="text-[#d29922] text-[16px]" />
      <div>
        <div className="text-label-caps font-label-caps text-[#d29922] uppercase">Not finished</div>
        <p className="text-on-surface-variant text-xs mt-1">{missing}</p>
      </div>
    </div>
  )
}
