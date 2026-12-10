import { useState } from 'react'
import { NumberInput } from '../../shared/components/NumberInput'
import { useI18n } from '../../i18n'
export type WallStroke = { a: [number, number]; b: [number, number] }
export function HoldingWalls({ strokes, setStrokes, active, editing, hasStart, start, cancel, undo, apply, disabled }: {
  strokes: WallStroke[]; setStrokes: (s: WallStroke[]) => void; active: boolean; editing: boolean; hasStart: boolean;
  start: () => void; cancel: () => void; undo: () => void; apply: () => void; disabled: boolean;
}) {
  const { t } = useI18n()
  const [helpOpen, setHelpOpen] = useState(strokes.length === 0)
  const clicks = strokes.length * 2 + (hasStart ? 1 : 0)
  return <section className="holding-walls" data-testid="holding-walls"><h3>{t('holding.walls')}</h3>
    <p>{t('holding.wallHelp')}</p>
    <div className="holding-wall-buttons">
      {!active && <button disabled={disabled} onClick={() => { setHelpOpen(false); start() }}>{t(strokes.length ? 'holding.redrawWalls' : 'holding.drawWalls')}</button>}
      {editing && <button disabled={disabled} onClick={cancel}>{t('holding.cancelDrawing')}</button>}
      {editing && <button disabled={disabled || clicks === 0} onClick={undo}>{t('holding.undoPoint')}</button>}
    </div>
    <p className="holding-wall-prompt" role="status" data-testid="holding-wall-prompt">
      {active ? t(hasStart ? 'holding.clickEnd' : 'holding.clickStart', { click: clicks + 1, wall: strokes.length + 1 })
        : t(editing && strokes.length === 2 ? 'holding.readyToApply' : strokes.length === 2 ? 'holding.wallsSaved' : 'holding.beginDrawing')}
    </p>
    <p>{t('holding.wallCount', { count: strokes.length })}</p>
    <button disabled={disabled || active || !editing || strokes.length !== 2} onClick={apply}>{t('holding.applyWalls')}</button>
    <details open={helpOpen} onToggle={e => setHelpOpen(e.currentTarget.open)}>
      <summary>{t('holding.howToDraw')}</summary>
    <figure className="holding-wall-example">
      <svg viewBox="0 0 320 190" role="img" aria-label={t('holding.diagramAlt')}>
        <path d="M115 40 Q105 40 105 60 L240 60 Q255 60 255 90 L255 115 Q255 140 235 140 L115 140 L105 160 L260 160 Q280 160 280 140 L280 60 Q280 40 260 40 Z" fill="#e2e8f0" stroke="#334155" strokeWidth="2" />
        <path d="M125 49 L245 49 Q267 49 267 75 L267 125 Q267 150 245 150 L125 150" fill="none" stroke="#64748b" strokeWidth="3" />
        <path d="M82 24 V72 M82 126 V174" stroke="#16803c" strokeWidth="5" />
        <path d="M15 92 H155 V108 H15" fill="#fee2e2" stroke="#dc2626" strokeWidth="2" />
        <path d="M37 100 H185 M177 95 L185 100 L177 105" fill="none" stroke="#b91c1c" strokeWidth="2" />
        {[[82,24],[82,72],[82,126],[82,174]].map(([x,y],i)=><g key={i}>
          <circle cx={x} cy={y} r="7" fill="white" stroke="#16803c" strokeWidth="2" />
          <text x={x-18} y={y+4} textAnchor="middle" fill="#166534" fontSize="13" fontWeight="bold">{i+1}</text>
        </g>)}
        <text x="175" y="27" textAnchor="middle" fill="#334155" fontSize="12">{t('holding.diagramSeal')}</text>
      </svg>
      <figcaption>{t('holding.diagramCaption')}</figcaption>
    </figure>
    <ol className="holding-wall-steps">
      <li>{t('holding.instructionsStart')}</li>
      <li>{t('holding.instructionsPoints')}</li>
      <li>{t('holding.instructionsApply')}</li>
    </ol>
    </details>
    {strokes.length > 0 && <details><summary>{t('holding.exactCoordinates')}</summary>
      <p>{t('holding.coordinateHelp')}</p>
      {strokes.map((wall, i) => <fieldset key={i} disabled={disabled || active}><legend>{t('holding.wallNumber', { number: i + 1 })}</legend>
        {(['a', 'b'] as const).flatMap((end) => ([0, 1] as const).map(axis => <NumberInput key={end + axis}
          label={t(end === 'a' ? 'holding.start' : 'holding.end') + ' ' + (axis ? 'Y' : 'X')} unit="mm"
          value={wall[end][axis]} onChange={v => { const next = structuredClone(strokes); next[i][end][axis] = v; setStrokes(next) }} />))}
      </fieldset>)}
    </details>}
  </section>
}
