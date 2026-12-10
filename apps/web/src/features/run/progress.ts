import type { Job, Revision } from '../../api'

export interface StepPlan {
  id?: string
  name: string
  role: 'body' | 'door' | null
  duration: number
}

/** The API's single computed summary for one submitted run. */
interface ServerProgress {
  plan?: Array<Record<string, unknown>>
  total_s?: number | null
  active?: number | null
  completed?: number
  percent?: number | null
  determinate?: boolean
  stage?: string
  waiting?: boolean
  waiting_for?: string
  complete?: boolean
  awaiting_extraction?: boolean
  publication_pending?: boolean
  publication?: string | null
  failed?: boolean
  cancelled?: boolean
  stale?: boolean
}

export interface ProgressView {
  /** False when no reliable fraction exists (unknown step, license wait, ...). */
  determinate: boolean
  /** 0–100 only when determinate. Never 100 before publication succeeds. */
  percent: number | null
  steps: StepPlan[]
  /** Index of the active step, or null when unknown/not started. */
  active: number | null
  /** Number of fully completed steps. */
  completed: number
  /** True only when the validated result is opened/published. */
  complete: boolean
  /** The solver is finished but extraction has not succeeded yet. */
  awaitingExtraction: boolean
  /** Machine stage for a localized label (queued, solver, extraction, ...). */
  stage: string
  /** True while no trustworthy sample exists yet. */
  waiting: boolean
  waitingFor: string
  /** Extraction succeeded but the portable result could not be written yet. */
  publicationPending: boolean
  publication: string | null
  failed: boolean
  cancelled: boolean
  stale: boolean
}

function setupSteps(setup: Revision['setup'] | null): StepPlan[] {
  if (!setup) return []
  if (setup.formulation === 'otr_followability') return ['Seating', 'Followability'].map(name => ({ name, role: null, duration: 1 }))
  if (setup.formulation === 'welt_followability') return [{ name: 'Followability', role: null, duration: 1 }]
  if (setup.analysis?.mode === 'holding_force') return [
    { name: 'Insertion', role: 'door', duration: setup.motion.duration },
    { name: 'Withdrawal', role: 'door', duration: setup.analysis.holding.withdrawal_duration },
  ]
  if (setup.analysis?.mode === 'body_then_door') {
    return [
      { name: 'Body seating', role: 'body', duration: setup.motion.body.duration },
      { name: 'Closing', role: 'door', duration: setup.motion.duration },
    ]
  }
  return [{ name: 'Closing', role: 'door', duration: setup.motion.duration }]
}

function normalize(value: string | null | undefined) {
  return (value ?? '').trim().toLowerCase()
}

function serverSummary(job: Job): ServerProgress | null {
  const value = job.progress as ServerProgress | undefined
  if (!value || typeof value !== 'object') return null
  const plan = Array.isArray(value.plan) ? value.plan : []
  if (!plan.length) return null
  return value
}

function serverSteps(summary: ServerProgress): StepPlan[] {
  return (summary.plan ?? []).map((row) => {
    const duration = row.duration
    const role = row.role
    return {
      id: typeof row.id === 'string' ? row.id : undefined,
      name: typeof row.name === 'string' ? row.name : 'Step',
      role: role === 'body' || role === 'door' ? role : null,
      duration: typeof duration === 'number' && Number.isFinite(duration) ? duration : 0,
    }
  })
}

/**
 * Progress from solver-reported step time and the submitted step durations.
 * The server computes the authoritative value from the immutable deck metadata
 * and the last accepted status-file row; the local calculation remains only for
 * historical payloads produced before that summary existed.
 */
export function progressOf(job: Job, setup: Revision['setup'] | null): ProgressView {
  const server = serverSummary(job)
  if (server) {
    const percent =
      typeof server.percent === 'number' && Number.isFinite(server.percent)
        ? Math.max(0, Math.min(100, server.percent))
        : null
    const determinate = Boolean(server.determinate) && percent !== null
    return {
      determinate,
      percent: determinate ? percent : null,
      steps: serverSteps(server),
      active:
        typeof server.active === 'number' && server.active >= 0 ? server.active : null,
      completed: typeof server.completed === 'number' ? server.completed : 0,
      complete: Boolean(server.complete),
      awaitingExtraction: Boolean(server.awaiting_extraction),
      stage: typeof server.stage === 'string' ? server.stage : 'waiting',
      waiting: Boolean(server.waiting),
      waitingFor: typeof server.waiting_for === 'string' ? server.waiting_for : '',
      publicationPending: Boolean(server.publication_pending),
      publication: typeof server.publication === 'string' ? server.publication : null,
      failed: Boolean(server.failed),
      cancelled: Boolean(server.cancelled),
      stale: Boolean(server.stale),
    }
  }

  const steps = setupSteps(setup)
  const complete = job.solver === 'Succeeded' && job.extraction === 'Succeeded'
  const solverDone = job.solver === 'Succeeded'
  const reported = normalize(job.step)
  let active: number | null = null
  if (reported) {
    const found = steps.findIndex((step) => normalize(step.name) === reported)
    if (found >= 0) active = found
    else if (/^\d+$/.test(reported)) {
      const ordinal = Number(reported)
      if (ordinal >= 1 && ordinal <= steps.length) active = ordinal - 1
    }
  }
  const base = {
    steps,
    stage: 'waiting',
    waiting: false,
    waitingFor: '',
    publicationPending: false,
    publication: null,
    failed: job.solver === 'Failed',
    cancelled: job.solver === 'Cancelled',
    stale: false,
  }
  if (solverDone) {
    return {
      ...base,
      determinate: true,
      percent: complete ? 100 : 99,
      steps,
      active: steps.length - 1,
      completed: steps.length,
      complete,
      awaitingExtraction: !complete,
      stage: complete ? 'complete' : 'extraction',
    }
  }
  const activeStage = ['Queued', 'Preparing', 'Running', 'Waiting for license'].includes(
    job.solver,
  )
  if (!activeStage || !steps.length) {
    return {
      ...base,
      determinate: false,
      percent: null,
      active,
      completed: 0,
      complete: false,
      awaitingExtraction: false,
      stage: job.solver === 'Queued' ? 'queued' : base.failed ? 'failed' : base.cancelled ? 'cancelled' : 'waiting',
    }
  }
  if (job.solver === 'Queued') {
    return {
      ...base,
      determinate: true,
      percent: 0,
      active: null,
      completed: 0,
      complete: false,
      awaitingExtraction: false,
      stage: 'queued',
    }
  }
  if (active === null || typeof job.step_time !== 'number') {
    return {
      ...base,
      determinate: false,
      percent: null,
      active,
      completed: 0,
      complete: false,
      awaitingExtraction: false,
      stage: job.solver === 'Waiting for license' ? 'license' : 'solver',
      waiting: job.solver !== 'Waiting for license',
      waitingFor: job.solver === 'Waiting for license' ? 'license' : 'solver',
    }
  }
  const total = steps.reduce((sum, step) => sum + Math.max(0, step.duration), 0)
  if (!(total > 0)) {
    return {
      ...base,
      determinate: false,
      percent: null,
      active,
      completed: active,
      complete: false,
      awaitingExtraction: false,
      stage: 'solver',
    }
  }
  const before = steps
    .slice(0, active)
    .reduce((sum, step) => sum + Math.max(0, step.duration), 0)
  const current = Math.min(Math.max(0, job.step_time), Math.max(0, steps[active].duration))
  const percent = Math.min(99, Math.max(0, ((before + current) / total) * 100))
  return {
    ...base,
    determinate: true,
    percent,
    active,
    completed: active,
    complete: false,
    awaitingExtraction: false,
    stage: 'solver',
  }
}

export function isStale(job: Job, nowSeconds: number, threshold = 30) {
  const server = serverSummary(job)
  if (server) return Boolean(server.stale)
  const active =
    ['Queued', 'Preparing', 'Running', 'Waiting for license'].includes(job.solver) ||
    ['Queued', 'Running'].includes(job.extraction)
  if (!active) return false
  const stamp = job.heartbeat ?? job.started ?? job.created
  return !!stamp && nowSeconds - stamp > threshold
}
