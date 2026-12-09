import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import SHistogram from '../src/components/SHistogram.vue'

describe('SHistogram', () => {
  it('scales bar heights to the tallest bar', () => {
    const wrapper = mount(SHistogram, {
      props: { values: [2, 4, 8], width: 90, height: 40 },
    })
    const bars = wrapper.findAll('rect.s-histogram__bar')
    expect(bars).toHaveLength(3)
    const heights = bars.map((bar) => Number(bar.attributes('height')))
    expect(heights[2]).toBe(36) // tallest bar fills the plot area
    expect(heights[0]).toBe(9) // 2/8 of 36
    expect(heights[1]).toBe(18) // 4/8 of 36
  })

  it('highlights the requested bar indices in brand orange', () => {
    const wrapper = mount(SHistogram, {
      props: { values: [1, 2, 3], highlight: [1] },
    })
    const bars = wrapper.findAll('rect.s-histogram__bar')
    expect(bars[0]?.classes()).not.toContain('is-highlighted')
    expect(bars[1]?.classes()).toContain('is-highlighted')
    expect(bars[2]?.classes()).not.toContain('is-highlighted')
  })

  it('draws rounded bar tops and a baseline', () => {
    const wrapper = mount(SHistogram, { props: { values: [1, 2] } })
    expect(wrapper.findAll('rect.s-histogram__bar')[0]?.attributes('rx')).toBe('2')
    expect(wrapper.find('line').exists()).toBe(true)
  })

  it('treats invalid or negative data as an empty bar rather than a fake one', () => {
    const wrapper = mount(SHistogram, { props: { values: [Number.NaN, -3, 4] } })
    const bars = wrapper.findAll('rect.s-histogram__bar')
    expect(bars.map((bar) => Number(bar.attributes('height')))).toEqual([0, 0, 36])
  })

  it('summarizes the distribution for assistive tech', () => {
    const wrapper = mount(SHistogram, { props: { values: [1, 5, 3] } })
    expect(wrapper.attributes('role')).toBe('img')
    expect(wrapper.attributes('aria-label')).toBe('Distribution: 3 bars, peak 5')
  })

  it('reports an empty chart honestly', () => {
    const wrapper = mount(SHistogram, { props: { values: [] } })
    expect(wrapper.find('rect.s-histogram__bar').exists()).toBe(false)
    expect(wrapper.attributes('aria-label')).toBe('No data to chart')
    expect(wrapper.classes()).toContain('is-empty')
  })

  it('honours an explicit label', () => {
    const wrapper = mount(SHistogram, { props: { values: [1], label: 'Rainfall' } })
    expect(wrapper.attributes('aria-label')).toBe('Rainfall')
  })
})
