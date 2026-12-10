import { useMemo } from 'react'
import { useTranslate } from '../../i18n'
import { Plot } from '../../Plot'
import type { ResultFrame, ResultInstance } from '../../viewportModel'
import { originalSections, peakHeightChanges, type OtrMount } from './heightChange'

export function HeightChangePlot({ instances, frame, mount, step, localTime }: {
  instances: ResultInstance[]
  frame: ResultFrame | null
  mount?: OtrMount
  step?: string
  localTime?: number
}) {
  const t = useTranslate()
  const sections = useMemo(() => originalSections(
    instances.find(inst => inst.name === 'WS-1')?.nodes ?? [],
  ), [instances])
  const x = useMemo(() => sections.map(([s]) => s), [sections])
  const y = useMemo(() => peakHeightChanges(sections, frame, mount, step, localTime),
    [sections, frame, mount, step, localTime])
  return <>
    <p>{t(mount ? 'otr.heightHelp' : 'welt.heightHelp')}</p>
    <Plot x={x} y={y} xlabel={t('welt.station')} ylabel={t('welt.height')} label={t('welt.height')} />
  </>
}
