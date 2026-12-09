import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import SGauge from '../src/components/SGauge.vue'

describe('SGauge', () => {
  it('is a meter exposing the real reading', () => {
    const wrapper = mount(SGauge, { props: { value: 72, max: 100 } })
    const gauge = wrapper.find('[role="meter"]')
    expect(gauge.attributes('aria-valuenow')).toBe('72')
    expect(gauge.attributes('aria-valuemin')).toBe('0')
    expect(gauge.attributes('aria-valuemax')).toBe('100')
    expect(gauge.attributes('aria-label')).toBe('Gauge: 72 of 100')
  })

  it('clamps the reading into the scale and never invents one', () => {
    const over = mount(SGauge, { props: { value: 140, max: 100 } })
    expect(over.find('[role="meter"]').attributes('aria-valuenow')).toBe('100')
    expect(over.find('.s-gauge__number').text()).toBe('100')

    const under = mount(SGauge, { props: { value: -5, max: 100 } })
    expect(under.find('[role="meter"]').attributes('aria-valuenow')).toBe('0')
    expect(under.find('.s-gauge__number').text()).toBe('0')
  })

  it('sweeps the progress arc by the real fraction', () => {
    const wrapper = mount(SGauge, { props: { value: 25, max: 100 } })
    expect(wrapper.find('path.s-gauge__progress').attributes('stroke-dashoffset')).toBe('0.75 1')
  })

  it('places the marker on the arc at theta = PI * (1 - fraction)', () => {
    const half = mount(SGauge, { props: { value: 50, max: 100, size: 100 } })
    // radius = size/2 - stroke/2 - 2 = 42; half way is straight up from centre
    const marker = half.find('circle.s-gauge__marker')
    expect(Number(marker.attributes('cx'))).toBeCloseTo(50, 5)
    expect(Number(marker.attributes('cy'))).toBeCloseTo(8, 5)

    const empty = mount(SGauge, { props: { value: 0, max: 100, size: 100 } })
    const start = empty.find('circle.s-gauge__marker')
    // theta = PI puts the empty marker at the left end of the sweep.
    expect(Number(start.attributes('cx'))).toBeCloseTo(8, 5)
    expect(Number(start.attributes('cy'))).toBeCloseTo(50, 5)
  })

  it('renders the /max unit suffix', () => {
    const wrapper = mount(SGauge, { props: { value: 3, max: 5 } })
    expect(wrapper.find('.s-display-unit').text()).toBe('/5')
    expect(wrapper.find('.s-gauge__number').text()).toBe('3')
  })

  it('handles a non-positive maximum without dividing by zero', () => {
    const wrapper = mount(SGauge, { props: { value: 3, max: 0 } })
    expect(wrapper.find('[role="meter"]').attributes('aria-valuenow')).toBe('0')
    expect(wrapper.find('path.s-gauge__progress').attributes('stroke-dashoffset')).toBe('1 1')
  })

  it('honours an explicit label', () => {
    const wrapper = mount(SGauge, { props: { value: 1, max: 2, label: 'Health' } })
    expect(wrapper.find('[role="meter"]').attributes('aria-label')).toBe('Health')
  })
})
