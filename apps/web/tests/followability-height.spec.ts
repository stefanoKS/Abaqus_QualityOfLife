import { expect, test } from '@playwright/test'
import { originalSections, peakHeightChanges } from '../src/features/run/heightChange'

test('Welt compares independent section peaks, even when the highest node changes', () => {
  const layers = originalSections([[1, 0, 5, 0], [2, 1, 3, 0], [3, 0, 8, -2], [4, 1, 6, -2]])
  const frame = (dy: number[]) => ({
    time: 0, displacements: { 'WS-1': dy.map((v, i) => [i + 1, 0, v, 0]) },
  })
  expect(peakHeightChanges(layers, frame([0, 0, 0, 0]))).toEqual([0, 0])
  expect(peakHeightChanges(layers, frame([-4, 1, 2, 0]))).toEqual([-1, 2])
  expect(peakHeightChanges(layers, frame([-4, 1, 2]))).toEqual([-1, null])
})

test('OTR separates laydown from height change on the tilted arc, tangent and free tip', () => {
  const radius = 10, tilt = Math.PI / 6, stations = [0, 3, 8, 12]
  const nodes = stations.flatMap((s, i) => [[2*i+1, 0, 0, s], [2*i+2, -4*Math.sin(tilt), 4*Math.cos(tilt), s]])
  const sections = originalSections(nodes)
  const mount = { length: 12, guide_length: 8, base_tilt: 30, tangent_angle: 60, radius }
  const zero = { time: 0, displacements: { 'WS-1': nodes.map(([id]) => [id, 0, 0, 0]) } }
  expect(peakHeightChanges(sections, zero, mount, 'Seating', 0)).toEqual([0, 0, 0, 0])
  expect(peakHeightChanges(sections, zero, mount, 'Followability')).toEqual([null, null, null, null])
  for (const sign of [1, -1]) {
    mount.tangent_angle = 90 - sign * 30
    for (const time of [0.5, 1]) {
      for (const compress of [0, 0.75]) {
        const u = nodes.map(([id, , y, s]) => {
          const arc = radius * Math.PI / 6
          const b = Math.min(s, time === 1 ? arc : arc / 2), angle = sign * b / radius
          const cy = -sign * radius * (1 - Math.cos(angle)) - (s - b) * Math.sin(angle)
          const cz = radius * Math.sin(b / radius) + (s - b) * Math.cos(angle)
          const d = id % 2 === 0 ? -compress : 0
          const rolledY = y + d * Math.cos(tilt)
          return [id, -d * Math.sin(tilt), cy + rolledY * Math.cos(angle) - y,
            cz + rolledY * Math.sin(angle) - s]
        })
        const delta = peakHeightChanges(sections, { time, displacements: { 'WS-1': u } },
          mount, 'Followability', time)
        for (const value of delta) expect(value).toBeCloseTo(-compress, 10)
      }
    }
  }
})
