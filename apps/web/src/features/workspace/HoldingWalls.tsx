import { NumberInput } from '../../shared/components/NumberInput'
import { useI18n } from '../../i18n'
export type WallStroke = { a: [number, number]; b: [number, number] }
export function HoldingWalls({ strokes, setStrokes, active, start, cancel, apply, disabled }: {
  strokes: WallStroke[]; setStrokes: (s: WallStroke[]) => void; active: boolean;
  start: () => void; cancel: () => void; apply: () => void; disabled: boolean;
}) {
  const { t } = useI18n()
  return <section data-testid="holding-walls"><h3>{t('holding.walls')}</h3>
    <p>{t('holding.wallHelp')}</p>
    <button disabled={disabled} onClick={active ? cancel : start}>{t(active ? 'holding.cancelDrawing' : 'holding.drawWalls')}</button>
    <p aria-live="polite">{t('holding.wallCount', { count: strokes.length })}</p>
    {strokes.map((wall, i) => <fieldset key={i} disabled={disabled}><legend>{t('holding.wallNumber', { number: i + 1 })}</legend>
      {(['a', 'b'] as const).flatMap((end) => ([0, 1] as const).map(axis => <NumberInput key={end + axis}
        label={t(end === 'a' ? 'holding.start' : 'holding.end') + ' ' + (axis ? 'Y' : 'X')} unit="mm"
        value={wall[end][axis]} onChange={v => { const next = structuredClone(strokes); next[i][end][axis] = v; setStrokes(next) }} />))}
    </fieldset>)}
    <button disabled={disabled || strokes.length !== 2} onClick={apply}>{t('holding.applyWalls')}</button>
  </section>
}
