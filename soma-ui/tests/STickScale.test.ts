import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import STickScale from '../src/components/STickScale.vue'

describe('STickScale', () => {
  it('is a meter exposing the real reading', () => {
    const wrapper = mount(STickScale, {
      props: { value: 62, min: 0, max: 100, optimal: [30, 70] },
    })
    const scale = wrapper.find('[role="meter"]')
    expect(scale.attributes('aria-valuenow')).toBe('62')
    expect(scale.attributes('aria-valuemin')).toBe('0')
    expect(scale.attributes('aria-valuemax')).toBe('100')
    expect(scale.attributes('aria-label')).toBe('Scale from 0 to 100, current value 62')
  })

  it('positions the marker at the real fraction of the scale', () => {
    const wrapper = mount(STickScale, {
      props: { value: 50, min: 0, max: 100 },
    })
    expect(wrapper.find('.s-tick-scale__marker').attributes('style')).toContain('left: 50%')
  })

  it('maps an offset minimum correctly', () => {
    const wrapper = mount(STickScale, {
      props: { value: 15, min: 10, max: 20 },
    })
    expect(wrapper.find('.s-tick-scale__marker').attributes('style')).toContain('left: 50%')
  })

  it('spans the optimal band between its bounds', () => {
    const wrapper = mount(STickScale, {
      props: { value: 50, min: 0, max: 100, optimal: [20, 80] },
    })
    const band = wrapper.find('.s-tick-scale__band')
    expect(band.attributes('style')).toContain('left: 20%')
    expect(band.attributes('style')).toContain('width: 60%')
  })

  it('clamps the marker inside the scale and never divides by zero', () => {
    const over = mount(STickScale, { props: { value: 5, min: 0, max: 0 } })
    expect(over.find('.s-tick-scale__marker').attributes('style')).toContain('left: 0%')
  })

  it('labels the scale endpoints and the optimal zone from the catalog', () => {
    const withBand = mount(STickScale, {
      props: { value: 50, min: 0, max: 100, optimal: [20, 80] },
    })
    const labels = withBand.findAll('.s-tick-scale__labels .s-mono-label')
    expect(labels.map((node) => node.text())).toEqual(['LOW', 'OPTIMAL', 'HIGH'])

    const noBand = mount(STickScale, { props: { value: 50, min: 0, max: 100 } })
    expect(noBand.findAll('.s-tick-scale__labels .s-mono-label')).toHaveLength(2)
  })

  it('honours an explicit label', () => {
    const wrapper = mount(STickScale, {
      props: { value: 9, min: 0, max: 10, label: 'Moisture' },
    })
    expect(wrapper.find('[role="meter"]').attributes('aria-label')).toBe('Moisture')
    expect(wrapper.find('.s-tick-scale__marker').classes()).toContain('s-tick-scale__marker')
  })
})
