import { AlertTriangle, Info } from 'lucide-react'
import { useI18n } from '../../i18n'
import type { TranslationKey } from '../../i18n'
import type {
  AssemblyAssessment,
  AssemblyIssue,
  AssemblyMotion,
} from './readiness'

/**
 * Measured assembled position and prescribed motion for the Motion and Review
 * stages.
 *
 * Every number comes from the geometry of the queued mesh. The panel's placement
 * (separated, touching, inside a cavity, uncertain), the complete-path clearance
 * and the predicted first geometric contact are distinct engineering results.
 * A geometric contact prediction is never presented as an Abaqus contact
 * pressure or a solved reaction force.
 */
export function AssemblyDiagnostics({
  assessment,
  dirty,
}: {
  assessment: AssemblyAssessment | null
  dirty: boolean
}) {
  const { t, formatNumber } = useI18n()
  const measured = !dirty && assessment ? assessment : null
  const issues: AssemblyIssue[] =
    measured?.issues && measured.issues.length
      ? measured.issues
      : measured?.code
        ? [
            {
              code: measured.code,
              stage: 'motion',
              role: 'door',
              label: 'door',
              message: measured.error ?? '',
              details: measured.details ?? {},
            },
          ]
        : []

  const roleName = (value: string | undefined) =>
    value === 'body' ? t('assembly.role.body') : t('assembly.role.door')

  /** The measured contact side is not limited to above/below on a curved return. */
  const sideName = (value: string | undefined) =>
    value === 'below'
      ? t('assembly.sideBelow')
      : value === 'left'
        ? t('assembly.sideLeft')
        : value === 'right'
          ? t('assembly.sideRight')
          : t('assembly.sideAbove')

  const placementName = (value: string | undefined) =>
    value === 'touching'
      ? t('assembly.placement.touching')
      : value === 'cavity'
        ? t('assembly.placement.cavity')
        : value === 'uncertain'
          ? t('assembly.placement.uncertain')
          : value === 'penetrating'
            ? t('assembly.placement.penetrating')
            : t('assembly.placement.separated')

  const pathName = (value: string | undefined) =>
    value === 'hold'
      ? t('assembly.hold')
      : value === 'touching'
        ? t('assembly.path.touching')
        : value === 'contact'
          ? t('assembly.path.contact')
          : value === 'approaching'
            ? t('assembly.path.approaching')
            : value === 'away'
              ? t('assembly.path.away')
              : value === 'tangential'
                ? t('assembly.path.tangential')
                : t('assembly.path.prescribed')

  const basisName = (value: string | undefined) =>
    value === 'undeformed_reference_conditional'
      ? t('assembly.basis.conditional')
      : value === 'legacy_vertical_reference'
        ? t('assembly.basis.legacy')
        : t('assembly.basis.undeformed')

  function number(value: unknown): string | null {
    return typeof value === 'number' && Number.isFinite(value)
      ? formatNumber(value)
      : null
  }

  /** A near miss is a sub-0.1 mm measurement: three digits would hide it. */
  function precise(value: unknown): string | null {
    if (typeof value !== 'number' || !Number.isFinite(value)) return null
    return formatNumber(value, Math.abs(value) < 0.1 ? 5 : 3)
  }

  function issueText(issue: AssemblyIssue): string {
    const details = issue.details ?? {}
    const vars = {
      label: details.component ? issue.label : roleName(
        typeof details.label === 'string'
          ? details.label
          : typeof issue.label === 'string'
            ? issue.label
            : undefined,
      ),
      depth:
        typeof details.interior_depth_mm === 'number'
          ? formatNumber(details.interior_depth_mm)
          : typeof details.depth === 'number'
            ? formatNumber(details.depth)
            : '',
      length:
        typeof details.intersection_length_mm === 'number'
          ? formatNumber(details.intersection_length_mm)
          : '',
      side: sideName(typeof details.side === 'string' ? details.side : undefined),
    }
    const assemblyKey = ('assembly.issue.' + issue.code) as TranslationKey
    const text = t(assemblyKey, vars)
    if (text !== assemblyKey) return text
    // A profile/mesh/role rejection raised by the deck writer may only have a
    // readiness dictionary entry. Never render a raw key: use the localized
    // readiness text, then the backend's own explanation.
    const readinessKey = ('readiness.' + issue.code) as TranslationKey
    const fallback = t(readinessKey, vars)
    return fallback === readinessKey ? issue.message || text : fallback
  }

  function motionRows(motion: AssemblyMotion) {
    // A hold is an effective stroke of zero. ``travel_mm`` is only the signed Y
    // component, so a horizontal 10 mm move must never read as a hold.
    const hold =
      motion.hold === true ||
      (motion.hold === undefined && motion.stroke_mm === undefined && motion.travel_mm === 0)
    const delta =
      motion.delta_mm ??
      (motion.direction && motion.stroke_mm !== undefined
        ? [motion.direction[0] * motion.stroke_mm, motion.direction[1] * motion.stroke_mm]
        : null)
    const stroke = number(motion.stroke_mm ?? (delta ? Math.hypot(delta[0], delta[1]) : null))
    const angle = number(motion.angle_deg)
    const dx = delta ? number(delta[0]) : null
    const dy = delta ? number(delta[1]) : null
    const initialClearance = number(motion.initial_clearance_mm ?? motion.clearance_mm)
    const minimumClearance = precise(motion.minimum_clearance_mm)
    const finalClearance = precise(motion.final_clearance_mm)
    const reference = motion.reference_near_contact
    const referenceClearance = precise(reference?.minimum_clearance_mm)
    const referenceUncertainty = precise(
      reference?.uncertainty_mm ?? motion.reference_uncertainty_mm,
    )
    const closestPair = motion.closest_pair
    const pairDistance = precise(closestPair?.distance_mm)
    const firstContact = number(motion.first_contact_fraction)
    const firstContactTravel =
      firstContact !== null && delta
        ? formatNumber(Math.abs(Number(firstContact)) * Math.hypot(delta[0], delta[1]))
        : null
    return (
      <dl data-testid={'assembly-' + motion.role}>
        <div>
          <dt>{t('assembly.placement')}</dt>
          <dd>{placementName(motion.placement_kind)}</dd>
        </div>
        <div>
          <dt>{t('assembly.clearance')}</dt>
          <dd>
            {initialClearance !== null
              ? `${initialClearance} mm`
              : t('assembly.unavailable')}
          </dd>
        </div>
        <div>
          <dt>{t('assembly.mountedSide')}</dt>
          <dd>{sideName(motion.side)}</dd>
        </div>
        <div>
          <dt>{t('assembly.offset')}</dt>
          <dd>
            {number(motion.initial_offset_mm) !== null
              ? `${number(motion.initial_offset_mm)} mm`
              : t('assembly.unavailable')}
          </dd>
        </div>
        <div>
          <dt>{t('assembly.stroke')}</dt>
          <dd>
            {hold
              ? t('assembly.hold')
              : `${stroke ?? t('assembly.unavailable')} mm${
                  angle !== null ? ' · ' + angle + '°' : ''
                }`}
          </dd>
        </div>
        <div>
          <dt>{t('assembly.displacement')}</dt>
          <dd data-testid={'assembly-delta-' + motion.role}>
            {dx !== null && dy !== null
              ? `ΔX ${Number(dx) >= 0 ? '+' : ''}${dx} mm · ΔY ${
                  Number(dy) >= 0 ? '+' : ''
                }${dy} mm`
              : t('assembly.unavailable')}
          </dd>
        </div>
        <div>
          <dt>{t('assembly.motionStatus')}</dt>
          <dd>{hold ? t('assembly.hold') : t('assembly.moving')}</dd>
        </div>
        <div>
          <dt>{t('assembly.motionResult')}</dt>
          <dd>{pathName(motion.path)}</dd>
        </div>
        {motion.reaches_initial_gap && firstContact !== null ? (
          <div>
            <dt>{t('assembly.firstContact')}</dt>
            <dd data-testid={'assembly-contact-' + motion.role}>
              {firstContactTravel !== null
                ? `${firstContactTravel} mm (${Math.round(Number(firstContact) * 1000) / 10} %)`
                : `${Math.round(Number(firstContact) * 1000) / 10} %`}
            </dd>
          </div>
        ) : (
          <div>
            <dt>{t('assembly.closestApproach')}</dt>
            <dd data-testid={'assembly-minimum-' + motion.role}>
              {minimumClearance !== null
                ? `${minimumClearance} mm`
                : t('assembly.unavailable')}
            </dd>
          </div>
        )}
        {motion.reaches_initial_gap !== true && finalClearance !== null && (
          <div>
            <dt>{t('assembly.finalClearance')}</dt>
            <dd data-testid={'assembly-final-' + motion.role}>{finalClearance} mm</dd>
          </div>
        )}
        {referenceClearance !== null && pairDistance !== null && (
          <div>
            <dt>{t('assembly.referenceGap')}</dt>
            <dd data-testid={'assembly-reference-' + motion.role}>{referenceClearance} mm</dd>
          </div>
        )}
        <div>
          <dt>{t('assembly.basis')}</dt>
          <dd>{basisName(motion.assessment_basis)}</dd>
        </div>
      </dl>
    )
  }

  const motions = measured?.panels ?? [measured?.door, measured?.body].filter((m): m is AssemblyMotion => !!m)
  const shortfalls = motions.filter(
    (motion): motion is AssemblyMotion =>
      !!motion && motion.hold !== true && motion.reaches_initial_gap !== true
  )

  return (
    <section
      className="assembly-diagnostics"
      data-testid="assembly-diagnostics"
      data-state={
        dirty
          ? 'stale'
          : issues.length
            ? 'invalid'
            : measured?.door || measured?.body
              ? 'measured'
              : assessment?.error
                ? 'unavailable'
                : 'unmeasured'
      }
    >
      <h3>
        <Info />
        {t('assembly.title')}
      </h3>
      {dirty && (
        <p className="notice" data-testid="assembly-stale">
          {t('assembly.saveToRefresh')}
        </p>
      )}
      {!dirty &&
        issues.map((issue, index) => (
          <p
            className="error-text"
            role="alert"
            data-testid={'assembly-issue-' + issue.role}
            key={issue.role + '-' + issue.code + '-' + index}
          >
            <AlertTriangle />
            {issueText(issue)}
          </p>
        ))}
      {!dirty && !issues.length && assessment?.error && (
        <p className="error-text" role="alert" data-testid="assembly-unavailable">
          {assessment.error}
        </p>
      )}
      {!dirty && !assessment && (
        <p className="notice" data-testid="assembly-needs-mesh">
          {t('assembly.needsMesh')}
        </p>
      )}
      {motions.map(motion => (
        <div key={motion.instance}>
          <h4>{roleName(motion.role)}{motion.label && ' · ' + motion.label}</h4>
          {motionRows(motion)}
        </div>
      ))}
      {shortfalls.map((motion) => {
        const gap = precise(
          motion.minimum_clearance_mm ?? motion.final_clearance_mm ?? motion.clearance_mm,
        )
        const reference = precise(motion.reference_near_contact?.minimum_clearance_mm)
        const uncertainty = precise(
          motion.reference_near_contact?.uncertainty_mm ?? motion.reference_uncertainty_mm,
        )
        return (
          <div key={motion.instance}>
            <p className="notice" data-testid={'assembly-short-' + motion.role}>
              {t('assembly.gapNotReached', {
                label: motion.label || roleName(motion.role),
                travel: formatNumber(motion.stroke_mm ?? Math.abs(motion.travel_mm)),
                gap,
              })}
            </p>
            {reference !== null && uncertainty !== null && (
              <p
                className="quality-note subtle"
                data-testid={'assembly-reference-note-' + motion.role}
              >
                {t('assembly.referenceGapNote', { uncertainty, reference })}
              </p>
            )}
          </div>
        )
      })}
      {measured &&
        motions.some(
          (motion) => motion?.reaches_initial_gap && motion.hold !== true,
        ) && (
          <p className="quality-note subtle" data-testid="assembly-contact-caveat">
            {t('assembly.contactNotGuaranteed')}
          </p>
        )}
    </section>
  )
}
