import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import SSparkline from '../src/components/SSparkline.vue'

describe('SSparkline', () => {
  it('plots a polyline normalized to the data min/max', () => {
    const wrapper = mount(SSparkline, {
      props: { values: [10, 20, 30], width: 100, height: 40 },
    })
    const line = wrapper.find('path[stroke="var(--sft-accent)"]')
    expect(line.exists()).toBe(true)
    const d = line.attributes('d') ?? ''
    const points = d.split(/[ML]/).filter((p) => p.trim().length > 0)
    expect(points).toHaveLength(3)
    // first point sits at the bottom, last at the top of the plot area
    const [firstX, firstY] = (points[0] ?? '').trim().split(' ').map(Number)
    const [lastX, lastY] = (points[points.length - 1] ?? '').trim().split(' ').map(Number)
    expect(firstX).toBe(2)
    expect(lastX).toBe(98)
    expect(firstY).toBe(38)
    expect(lastY).toBe(2)
  })

  it('keeps a flat series in the middle instead of dividing by zero', () => {
    const wrapper = mount(SSparkline, {
      props: { values: [5, 5, 5], width: 100, height: 40 },
    })
    const d = wrapper.find('path[stroke="var(--sft-accent)"]').attributes('d') ?? ''
    const ys = d
      .split(/[ML]/)
      .filter((p) => p.trim().length > 0)
      .map((p) => Number(p.trim().split(' ')[1]))
    expect(new Set(ys).size).toBe(1)
    expect(ys[0]).toBe(20)
  })

  it('fills the area under the line with a gradient', () => {
    const wrapper = mount(SSparkline, { props: { values: [1, 4, 2] } })
    const area = wrapper.find('path[fill^="url(#"]')
    expect(area.exists()).toBe(true)
    expect(wrapper.find('linearGradient stop').attributes('stop-color')).toBe('var(--sft-accent)')
  })

  it('honours area: false', () => {
    const wrapper = mount(SSparkline, { props: { values: [1, 4, 2], area: false } })
    expect(wrapper.find('path[fill^="url(#"]').exists()).toBe(false)
  })

  it('draws nothing but a track when there are fewer than two points', () => {
    for (const values of [[], [7]]) {
      const wrapper = mount(SSparkline, { props: { values } })
      expect(wrapper.find('path[stroke="var(--sft-accent)"]').exists()).toBe(false)
      expect(wrapper.find('line').exists()).toBe(true)
      expect(wrapper.attributes('aria-label')).toBe('Not enough data to draw a trend')
    }
  })

  it('summarizes the real data range for assistive tech', () => {
    const wrapper = mount(SSparkline, {
      props: { values: [2, 8, 5], label: 'Rainfall' },
    })
    expect(wrapper.attributes('role')).toBe('img')
    expect(wrapper.attributes('aria-label')).toBe('Rainfall')
  })

  it('summarizes unnamed charts from their own data', () => {
    const wrapper = mount(SSparkline, { props: { values: [2, 8, 5] } })
    expect(wrapper.attributes('aria-label')).toBe('Trend: 3 points from 2 to 8')
  })
})
