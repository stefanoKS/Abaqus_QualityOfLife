import { useEffect, useRef, useState } from 'react'

export type ImportPreview = {
  handles: [string, string]
  curves: { points: [number, number][]; highlight: boolean }[]
}

export default function RejectedDrawing({ preview, label, all, focus }: {
  preview: ImportPreview
  label: string
  all: string
  focus: string
}) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [focused, setFocused] = useState(true)

  useEffect(() => {
    const target = canvas.current
    const context = target?.getContext('2d')
    if (!target || !context) return
    const highlights = preview.curves.filter((curve) => curve.highlight)
    const draw = () => {
      const width = target.clientWidth
      const height = target.clientHeight
      if (!width || !height) return
      const ratio = window.devicePixelRatio || 1
      target.width = Math.round(width * ratio)
      target.height = Math.round(height * ratio)
      context.setTransform(ratio, 0, 0, ratio, 0, 0)
      context.fillStyle = '#f8fafc'
      context.fillRect(0, 0, width, height)
      let left = Infinity, right = -Infinity, bottom = Infinity, top = -Infinity
      for (const curve of focused ? highlights : preview.curves) {
        for (const [x, y] of curve.points) {
          left = Math.min(left, x)
          right = Math.max(right, x)
          bottom = Math.min(bottom, y)
          top = Math.max(top, y)
        }
      }
      const scale = Math.min(width * 0.82 / Math.max(0.05, right - left), height * 0.82 / Math.max(0.05, top - bottom))
      const cx = (left + right) / 2
      const cy = (top + bottom) / 2
      context.lineJoin = 'round'
      context.lineCap = 'round'
      const drawCurves = (curves: ImportPreview['curves'], stroke: string, weight: number) => {
        context.beginPath()
        for (const { points } of curves) {
          points.forEach(([x, y], i) => {
            const u = width / 2 + (x - cx) * scale
            const v = height / 2 - (y - cy) * scale
            if (i === 0) context.moveTo(u, v)
            else context.lineTo(u, v)
          })
        }
        context.strokeStyle = stroke
        context.lineWidth = weight
        context.stroke()
      }
      drawCurves(preview.curves, '#64748b', 1.25)
      drawCurves(highlights, '#ffffff', 6)
      drawCurves(highlights, '#b91c1c', 3)
    }
    const observer = new ResizeObserver(draw)
    observer.observe(target)
    draw()
    return () => observer.disconnect()
  }, [preview, focused])

  return (
    <div className="rejected-drawing">
      <div className="canvas-toolbar">
        <div className="segment">
          <button type="button" aria-pressed={focused} className={focused ? 'active' : ''} onClick={() => setFocused(true)}>{focus}</button>
          <button type="button" aria-pressed={!focused} className={!focused ? 'active' : ''} onClick={() => setFocused(false)}>{all}</button>
        </div>
      </div>
      <canvas ref={canvas} role="img" aria-label={label} />
    </div>
  )
}
