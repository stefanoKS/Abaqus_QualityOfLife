import type { Job } from '../../api'
import type { Translate } from '../../i18n'

export type ImportFailure = Pick<Job, 'mode' | 'off_plane' | 'diagnostic'>

export function sectionPlaneMessage(t: Translate, job: ImportFailure): string | null {
  if (job.mode !== 'IMPORT') return null
  const point = job.off_plane
  if (point) {
    const mm = (value: number) => value.toLocaleString('en-US', {
      useGrouping: false, maximumSignificantDigits: 17,
    })
    return t('import.offPlane', {
      kind: point.kind, handle: point.handle, layer: point.layer,
      z: mm(point.z_mm), tolerance: mm(point.tolerance_mm),
    })
  }
  if (job.diagnostic.includes('Spline points must be in the XY plane at Z = 0.') ||
      job.diagnostic === 'Move all section entities to the XY plane at Z = 0.') {
    return t('import.offPlaneLegacy')
  }
  return null
}
