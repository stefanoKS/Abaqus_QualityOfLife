import type { Translate, TranslationKey } from '../../i18n'

const codes = new Set(['license', 'disk', 'distortion', 'constraints', 'convergence',
  'terminated', 'input_or_analysis', 'process', 'incomplete'])

export function solverFailureMessage(t: Translate, diagnostic: string): string | null {
  const code = /^\[solver\.([a-z_]+)\]/.exec(diagnostic)?.[1]
  if (!code || !codes.has(code)) return null
  return t(('solver.failure.' + code) as TranslationKey)
}
