import { CURRENT_EVENT_SOURCE, type CheckedClaim, type Precedent } from '@/entities/types'

interface ClaimLineProps {
  claim: CheckedClaim
  precedents: Precedent[]
  reportUrl?: string
}

const SourceTag = ({ source, precedents, reportUrl }: { source: string } & Omit<ClaimLineProps, 'claim'>) => {
  const precedent = precedents.find((item) => item.id === source)
  const label = source === CURRENT_EVENT_SOURCE ? 'News report' : precedent ? `${source}: ${precedent.name}` : source
  const url = source === CURRENT_EVENT_SOURCE ? reportUrl : precedent?.sources[0]
  const className = 'inline-block mr-1 mt-0.5 px-1.5 rounded border border-outline-variant text-[10px] text-primary'

  return url ? (
    <a href={url} target="_blank" rel="noreferrer" className={`${className} hover:underline`}>
      {label}
    </a>
  ) : (
    <span className={className}>{label}</span>
  )
}

/** A statement with the evidence it cites. */
export const ClaimLine = ({ claim, precedents, reportUrl }: ClaimLineProps) => (
  <li className="text-xs text-on-surface">
    {claim.statement}{' '}
    {claim.status === 'assumption' && (
      <span className="inline-block px-1.5 rounded bg-[#d29922]/15 text-[10px] text-[#d29922]">Assumption: no source</span>
    )}
    {claim.status === 'invalid' && (
      <span className="inline-block px-1.5 rounded bg-error/15 text-[10px] text-error">
        Do not rely on this: the AI named a source that it was not given ({claim.invalid_sources.join(', ')})
      </span>
    )}
    <span className="block">
      {claim.sources
        .filter((source) => !claim.invalid_sources.includes(source))
        .map((source) => (
          <SourceTag key={source} source={source} precedents={precedents} reportUrl={reportUrl} />
        ))}
    </span>
  </li>
)
