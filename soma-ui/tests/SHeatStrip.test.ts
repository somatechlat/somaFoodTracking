import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import SHeatStrip from '../src/components/SHeatStrip.vue'

describe('SHeatStrip', () => {
  it('renders one cell per real value with normalized intensity', () => {
    const wrapper = mount(SHeatStrip, { props: { values: [1, 4, 2] } })
    const cells = wrapper.findAll('.s-heat-strip__cell')
    expect(cells).toHaveLength(3)
    expect(cells[0]?.attributes('style')).toContain('--sft-intensity: 0.25')
    expect(cells[1]?.attributes('style')).toContain('--sft-intensity: 1')
    expect(cells[2]?.attributes('style')).toContain('--sft-intensity: 0.5')
  })

  it('marks the peak cell in brand orange', () => {
    const wrapper = mount(SHeatStrip, { props: { values: [1, 4, 2, 4] } })
    const cells = wrapper.findAll('.s-heat-strip__cell')
    // First peak only; the twin keeps its intensity but not the accent.
    expect(cells[1]?.classes()).toContain('is-peak')
    expect(cells[3]?.classes()).not.toContain('is-peak')
    expect(wrapper.findAll('.s-heat-strip__cell.is-peak')).toHaveLength(1)
  })

  it('wraps into a grid when columns are set', () => {
    const wrapper = mount(SHeatStrip, { props: { values: [1, 2, 3, 4], columns: 2 } })
    expect(wrapper.attributes('style')).toContain('grid-template-columns: repeat(2, minmax(0, 1fr))')
  })

  it('treats invalid data as zero intensity rather than faking it', () => {
    const wrapper = mount(SHeatStrip, { props: { values: [Number.NaN, -2, 4] } })
    const cells = wrapper.findAll('.s-heat-strip__cell')
    expect(cells[0]?.attributes('style')).toContain('--sft-intensity: 0')
    expect(cells[1]?.attributes('style')).toContain('--sft-intensity: 0')
    expect(cells[2]?.attributes('style')).toContain('--sft-intensity: 1')
  })

  it('summarizes the activity for assistive tech', () => {
    const wrapper = mount(SHeatStrip, { props: { values: [1, 4, 2] } })
    expect(wrapper.attributes('role')).toBe('img')
    expect(wrapper.attributes('aria-label')).toBe('Activity: 3 values from 1 to 4')
  })

  it('reports an empty strip honestly', () => {
    const wrapper = mount(SHeatStrip, { props: { values: [] } })
    expect(wrapper.find('.s-heat-strip__cell').exists()).toBe(false)
    expect(wrapper.find('.s-heat-strip__track').exists()).toBe(true)
    expect(wrapper.attributes('aria-label')).toBe('No data to chart')
    expect(wrapper.classes()).toContain('is-empty')
  })

  it('honours an explicit label', () => {
    const wrapper = mount(SHeatStrip, { props: { values: [1], label: 'Harvest days' } })
    expect(wrapper.attributes('aria-label')).toBe('Harvest days')
  })
})
