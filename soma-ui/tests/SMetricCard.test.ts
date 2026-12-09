import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import SMetricCard from '../src/components/SMetricCard.vue'
import type { SMetricStat } from '../src/types'

const STATS: SMetricStat[] = [
  { label: 'vs last week', value: '+4%', tone: 'ok' },
  { label: 'target', value: '82%' },
]

describe('SMetricCard', () => {
  it('renders the mono label row and the display numeral with its unit', () => {
    const wrapper = mount(SMetricCard, {
      props: { label: 'Total yield', value: '128', unit: 'kg' },
    })
    expect(wrapper.find('.s-card__label').text()).toBe('Total yield')
    expect(wrapper.find('.s-display-number').text()).toBe('128')
    expect(wrapper.find('.s-display-unit').text()).toBe('kg')
  })

  it('renders the tone chip in the label row', () => {
    const wrapper = mount(SMetricCard, {
      props: { label: 'Yield', value: '1', chip: '+4%', chipTone: 'ok' },
    })
    const badge = wrapper.find('.s-card__chip .s-badge')
    expect(badge.exists()).toBe(true)
    expect(badge.classes()).toContain('s-badge--ok')
    expect(badge.text()).toBe('+4%')
  })

  it('omits the chip slot when no chip is given', () => {
    const wrapper = mount(SMetricCard, { props: { label: 'Yield', value: '1' } })
    expect(wrapper.find('.s-card__chip').exists()).toBe(false)
  })

  it('renders the comparison stats as a description list', () => {
    const wrapper = mount(SMetricCard, {
      props: { label: 'Yield', value: '128', stats: STATS },
    })
    const entries = wrapper.findAll('.s-metric-card__stat')
    expect(entries).toHaveLength(2)
    expect(wrapper.findAll('dt').map((n) => n.text())).toEqual(['vs last week', 'target'])
    expect(wrapper.find('.s-metric-card__stat .s-badge').text()).toBe('+4%')
  })

  it('links the corner affordance only when a destination exists', () => {
    const linked = mount(SMetricCard, {
      props: { label: 'Yield', value: '1', href: '/metrics/yield' },
    })
    const anchor = linked.find('a.s-metric-card__affordance')
    expect(anchor.exists()).toBe(true)
    expect(anchor.attributes('href')).toBe('/metrics/yield')
    expect(anchor.attributes('aria-label')).toBe('Open details')

    const plain = mount(SMetricCard, { props: { label: 'Yield', value: '1' } })
    expect(plain.find('a.s-metric-card__affordance').exists()).toBe(false)
  })

  it('marks linked cards for the brand hover and featured cards for the glow', () => {
    const wrapper = mount(SMetricCard, {
      props: { label: 'Yield', value: '1', href: '/y', featured: true },
    })
    expect(wrapper.find('.s-card').classes()).toContain('s-card--brand-hover')
    expect(wrapper.find('.s-card').classes()).toContain('s-card--featured')
  })

  it('renders a chart through the default slot', () => {
    const wrapper = mount(SMetricCard, {
      props: { label: 'Yield', value: '1' },
      slots: { default: '<svg data-test="chart"></svg>' },
    })
    expect(wrapper.find('[data-test="chart"]').exists()).toBe(true)
  })
})
