import { memo, useCallback, useEffect, useRef, useState } from 'react'
import { request, err } from '../../api'
import { useTranslate } from '../../i18n'
import { Plot } from '../../Plot'
import { HeightChangePlot } from './HeightChangePlot'
import type { OtrMount } from './heightChange'
import Viewport from '../../Viewport'
import type { Picked, ResultFrame, ResultInstance } from '../../viewportModel'

interface Snapshot {
  status: 'ready'
  dimension: '2D' | '3D'
  step: string
  step_ordinal: number
  frame_ordinal: number
  increment: number
  instances: ResultInstance[]
  frame: ResultFrame
  maximum: number
  guide?: number[][]
  otr_mount?: OtrMount
  local_time?: number
  curves?: Record<string, [number | null, number | null][]>
  force_unit?: string
}
type Reply = Snapshot | { status: 'waiting' | 'busy' | 'unavailable' | 'finished'; detail?: string }

export const RunningPreview = memo(function RunningPreview({ id, running }: { id: string; running: boolean }) {
  const t = useTranslate()
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null)
  const [status, setStatus] = useState<Reply['status'] | 'idle' | 'reading'>('idle')
  const [detail, setDetail] = useState('')
  const [auto, setAuto] = useState(false)
  const [minutes, setMinutes] = useState('2')
  const [panel, setPanel] = useState('')
  const [picked, select] = useState<Picked | null>(null)
  const pending = useRef<AbortController | null>(null)
  const refresh = useCallback(async () => {
    if (pending.current || !running) return
    const ac = new AbortController()
    pending.current = ac
    setStatus('reading')
    setDetail('')
    try {
      const reply = await request<Reply>('/api/jobs/' + id + '/preview', 'POST', undefined, ac.signal)
      if (ac.signal.aborted) return
      setStatus(reply.status)
      if (reply.status === 'ready') {
        setSnapshot(previous => {
          if (previous && (previous.step_ordinal > reply.step_ordinal ||
              (previous.step_ordinal === reply.step_ordinal && previous.frame_ordinal > reply.frame_ordinal))) return previous
          return reply
        })
      } else {
        setDetail(reply.detail ?? '')
      }
    } catch (error) {
      if (!ac.signal.aborted) { setStatus('unavailable'); setDetail(err(error)) }
    } finally {
      if (pending.current === ac) pending.current = null
    }
  }, [id, running])
  useEffect(() => () => { pending.current?.abort() }, [id])
  const interval = Number(minutes)
  const valid = Number.isInteger(interval) && interval >= 1 && interval <= 1440
  useEffect(() => {
    if (!auto || !valid || !running) return
    const timer = window.setInterval(() => void refresh(), interval * 60_000)
    return () => window.clearInterval(timer)
  }, [auto, valid, interval, running, refresh])
  const names = Object.keys(snapshot?.curves ?? {})
  const instance = names.includes(panel) ? panel : names[0]
  const curve = snapshot?.curves?.[instance] ?? []
  return (
    <section className="card odb-preview" data-testid="running-preview">
      <h3>{t('preview.title')}</h3>
      <div className="control-row">
        <button type="button" onClick={() => void refresh()} disabled={!running || status === 'reading'}>
          {t('preview.now')}
        </button>
        <label className="check">
          <input type="checkbox" checked={auto} disabled={!running} onChange={e => setAuto(e.target.checked)} />
          {t('preview.auto')}
        </label>
        {auto && (
          <label>
            {t('preview.minutes')}
            <input type="number" min="1" max="1440" step="1" value={minutes} aria-invalid={!valid}
              onChange={e => setMinutes(e.target.value)} />
          </label>
        )}
      </div>
      <p role="status">{t(running ? ('preview.' + status) as `preview.${typeof status}` : 'preview.finished')}</p>
      {detail && <small>{detail}</small>}
      {snapshot && (
        <>
          <p>{snapshot.step} · {t('preview.frame', {
            frame: snapshot.frame_ordinal,
            increment: snapshot.increment,
            time: Number(snapshot.frame.time.toPrecision(6)),
          })}</p>
          <div className="preview-figures">
            <div className="preview-viewport">
              <Viewport dimension={snapshot.dimension} display={null} mode="node" selection={picked} onSelect={select}
                results={{ instances: snapshot.instances, frame: snapshot.frame, guide: snapshot.guide, extent: snapshot.maximum }}
                deformed deformationScale={1} resultComponent="magnitude" resultUnit="mm"
                resultRange={snapshot.maximum} resultLabel={t('run.field.Umag')} plain />
            </div>
            {(snapshot.guide || names.length > 0) && (
              <div className="preview-plot">
                {snapshot.guide && (
                  <HeightChangePlot instances={snapshot.instances} frame={snapshot.frame} mount={snapshot.otr_mount}
                    step={snapshot.step} localTime={snapshot.local_time} />
                )}
                {names.length > 1 && (
                  <label>
                    {t('preview.panel')}
                    <select value={instance} onChange={e => setPanel(e.target.value)}>
                      {names.map(name => <option key={name}>{name}</option>)}
                    </select>
                  </label>
                )}
                {curve.length > 0 && (
                  <Plot x={curve.map(row => row[0])} y={curve.map(row => row[1])}
                    xlabel={t('run.displacementAxis')} ylabel={t('run.forceAxis', { unit: snapshot.force_unit })}
                    label={instance} />
                )}
              </div>
            )}
          </div>
        </>
      )}
    </section>
  )
})
