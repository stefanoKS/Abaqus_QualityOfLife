import { useI18n } from '../../i18n'
import type { Project } from '../../api'

/** XZ plan view in mm. The initial tangent points along −Z. */
export function WeltPathDiagram({ spec }: { spec: Project['extrusion'] }) {
  const { t, formatNumber } = useI18n()
  const { length, radius, tangent_angle: angle } = spec
  const beta = (90 - angle) * Math.PI / 180
  const turn = Math.abs(beta)
  const side = Math.sign(beta)
  const arcLength = radius * turn
  if (arcLength > length + 1e-9) {
    return <p className="notice" role="status">{t('welt.shortPath', { length: formatNumber(arcLength) })}</p>
  }

  // Plot (X, −Z) using an equal scale on the two axes. A distant curvature
  // center is clipped so a nearly straight guide remains legible.
  const arcPoint = (phi: number) => [side * 2 * radius * Math.sin(phi / 2) ** 2, radius * Math.sin(phi)]
  const tangent = arcPoint(turn)
  const tail = Math.max(0, length - arcLength)
  const end = [tangent[0] + tail * Math.sin(beta), tangent[1] + tail * Math.cos(beta)]
  const centerX = side * radius
  const showCenter = turn > 0 && radius <= 1.35 * length
  const minX = Math.min(0, end[0], showCenter ? centerX : 0)
  const maxX = Math.max(0, end[0], showCenter ? centerX : 0)
  const scale = Math.min(146 / Math.max(1e-12, maxX - minX), 108 / Math.max(1e-12, end[1]))
  const ox = 91 - (minX + maxX) * scale / 2
  const oy = 123
  const screen = ([x, z]: number[]) => [ox + x * scale, oy - z * scale]
  const origin = screen([0, 0])
  const joint = screen(tangent)
  const tip = screen(end)
  const mid = screen(arcPoint(turn / 2))
  const center = screen([centerX, 0])
  const leaderEnd = showCenter ? center : [mid[0] + side * 25, mid[1] + 4]
  const alpha = angle * Math.PI / 180
  const onGauge = (distance: number) => [236 + distance * Math.cos(alpha), 98 - distance * Math.sin(alpha)]
  return (
    <figure className="welt-path-diagram" data-testid="welt-path-diagram">
      <figcaption>{t('welt.planView')}</figcaption>
      <svg viewBox="0 0 300 153" role="img"
        aria-label={t('welt.pathDimensions', { radius: formatNumber(radius), angle: formatNumber(angle) })}>
        <g fill="none">
          <path className="diagram-reference" d={`M ${ox} ${oy} v -111`} />
          <path className="diagram-guide" data-testid="welt-plan-guide" data-tip={end.join(',')}
            d={`M ${origin} ${turn ? `A ${radius * scale} ${radius * scale} 0 0 ${side > 0 ? 1 : 0} ${joint}` : ''} L ${tip}`} />
          {turn > 0 && <path className="diagram-radius" d={`M ${mid} L ${leaderEnd}`} />}
          {showCenter && <path className="diagram-radius" d={`M ${center[0]-3} ${center[1]} h6 m-3 -3 v6`} />}
          <path className="diagram-axis" d="M 192 98 H 283 M 236 98 V 46" />
          <path className="diagram-guide" d={`M236 98 L${onGauge(40)}`} />
          {angle > 0 && <path className="diagram-radius" d={`M255 98 A19 19 0 0 0 ${onGauge(19)}`} />}
        </g>
        <circle cx={ox} cy={oy} r="3" /><circle cx={joint[0]} cy={joint[1]} r="2.5" />
        <circle cx={tip[0]} cy={tip[1]} r="3" />
        <text x="10" y="146">{turn ? `R ${formatNumber(radius)} mm` : t('welt.straightGuide')}</text>
        <text x="263" y="113">+X</text><text x="241" y="47">−Z</text>
        <text x="236" y="146" textAnchor="middle">α {formatNumber(angle)}°</text>
      </svg>
    </figure>
  )
}
