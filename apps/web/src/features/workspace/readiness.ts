import type { Translate, TranslationKey } from '../../i18n'
import type { StageId } from './stages'

/**
 * One revision-readiness document, calculated by the API and shared by the
 * sidebar, the action group and the direct API acceptance tests. Preparation
 * and submission are separate decisions: a missing or stale deck never blocks
 * preparation.
 */
/** Structured finding parameter: a localized scalar, or measured evidence. */
export type FindingParam =
  | string
  | number
  | boolean
  | null
  | undefined
  | FindingParam[]
  | { [key: string]: FindingParam }

export interface ReadinessFinding {
  code: string
  stage: string
  action: string
  severity: 'blocker' | 'warning' | 'info'
  artifact: string | null
  params: Record<string, FindingParam>
  /** Actions this finding prevents: ``prepare`` and/or ``submit``. */
  actions?: string[]
}

/** One measured rigid-profile placement on the assembled mesh. */
export interface AssemblyMotion {
  role: 'door' | 'body'
  label?: string
  instance: string
  /** Measured contact side; a curved/oblique profile can sit left or right. */
  side: 'above' | 'below' | 'left' | 'right'
  direction: number[]
  initial_offset_mm: number
  clearance_mm: number
  travel_mm: number
  duration_s: number
  /** True when the effective stroke is exactly 0 (a hold). */
  hold?: boolean
  reaches_initial_gap: boolean
  angle_deg?: number
  delta_mm?: number[]
  /** New structured geometry results; null/absent means "not measured". */
  placement_kind?: 'separated' | 'touching' | 'cavity' | 'uncertain' | 'penetrating'
  initial_clearance_mm?: number | null
  minimum_clearance_mm?: number | null
  final_clearance_mm?: number | null
  minimum_clearance_fraction?: number | null
  first_contact_fraction?: number | null
  clearance_witness_mm?: number[] | null
  stroke_mm?: number
  path?: 'hold' | 'touching' | 'contact' | 'approaching' | 'away' | 'tangential' | 'prescribed'
  assessment_basis?:
    | 'undeformed_reference'
    | 'undeformed_reference_conditional'
    | 'legacy_vertical_reference'
  conditional_on_previous_deformation?: boolean
  /** Predicted first geometric contact along the prescribed path. */
  contact_target?: {
    element_ids?: string[]
    seal_segments?: number[][]
    witness_mm?: number[] | null
    fraction?: number | null
    travel_mm?: number | null
    initial_gap_mm?: number | null
    approach?: number[] | null
  } | null
  /**
   * Exact closest pair over the full prescribed motion for a path that stops
   * short. Both points are assembled model millimetres; the pair is the measured
   * gap, never a contact prediction.
   */
  closest_pair?: {
    distance_mm?: number | null
    on_seal_mm?: number[] | null
    on_profile_mm?: number[] | null
    element?: string | number | null
    fraction?: number | null
  } | null
  /** Canonical drawing-geometry re-measurement of a near miss. */
  reference_near_contact?: {
    minimum_clearance_mm?: number | null
    final_clearance_mm?: number | null
    witness_mm?: number[] | null
    on_profile_mm?: number[] | null
    basis?: string
    uncertainty_mm?: number | null
  } | null
  reference_uncertainty_mm?: number | null
}

/** One independent role-specific blocker retained by the assembly assessment. */
export interface AssemblyIssue {
  code: string
  stage: string
  role: 'door' | 'body' | string
  label: string
  message: string
  details: Record<string, unknown>
}

/**
 * Geometric assembly measurement from the queued mesh. This is not solver
 * evidence: it says whether the commanded travel can cross the measured gap,
 * never that contact occurs.
 */
export interface AssemblyAssessment {
  panels?: AssemblyMotion[]
  door: AssemblyMotion | null
  body: AssemblyMotion | null
  /** Every independent role blocker; a door failure never hides the body. */
  issues?: AssemblyIssue[]
  /** Explicit assessment basis for the whole sequential analysis. */
  basis?: string
  /** Stable first clearance code, kept for older consumers. */
  code?: string
  error?: string
  details?: Record<string, unknown>
}

export interface ActionDecision {
  allowed: boolean
  issues: ReadinessFinding[]
}

export interface StageState {
  state: 'complete' | 'incomplete' | 'blocked'
  code?: string
  warning?: string
}

export interface Readiness {
  revision: string
  project: string
  number: number
  head: string
  state: 'empty' | 'blocked' | 'ready' | 'running' | 'failed'
  findings: ReadinessFinding[]
  first_blocker: ReadinessFinding | null
  next_action: { stage: string; action: string } | null
  counts: Record<string, unknown>
  can_prepare: boolean
  can_submit: boolean
  setup_issues: ReadinessFinding[]
  submit_issues: ReadinessFinding[]
  actions: { prepare: ActionDecision; submit: ActionDecision }
  stage_states: Record<StageId, StageState>
  /** Null before a compatible mesh exists. */
  assembly?: AssemblyAssessment | null
  updated: string
  setup_updated: string
}

/** Stable reason code to localized explanation. */
export function findingKey(code: string): TranslationKey {
  return ('readiness.' + code) as TranslationKey
}

export function blockerCount(document: Readiness | null) {
  return document ? document.findings.filter((f) => f.severity === 'blocker').length : 0
}

/**
 * Translate the structured parameters of a readiness finding.
 *
 * Role and side values are engineering identifiers from the API; they are
 * localized here so an English token never leaks into the Japanese interface.
 */
export function findingVars(
  finding: ReadinessFinding,
  t: Translate,
): Record<string, string | number | null | undefined> {
  const vars: Record<string, string | number | null | undefined> = {}
  for (const [key, value] of Object.entries(finding.params)) {
    // Only localized scalars become message variables; measured evidence such
    // as element lists stays structured and is never interpolated as text.
    if (
      typeof value === 'string' ||
      typeof value === 'number' ||
      value === null ||
      value === undefined
    )
      vars[key] = value
  }
  if (vars.label === 'door' || vars.label === 'body')
    vars.label = t(('assembly.role.' + vars.label) as TranslationKey)
  if (vars.side === 'above') vars.side = t('assembly.sideAbove')
  else if (vars.side === 'below') vars.side = t('assembly.sideBelow')
  else if (vars.side === 'left') vars.side = t('assembly.sideLeft')
  else if (vars.side === 'right') vars.side = t('assembly.sideRight')
  return vars
}
