import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import SStatStrip from '../src/components/SStatStrip.vue'
import type { SStatItem } from '../src/types'

const STATS: SStatItem[] = [
  { label: 'Area', value: '12', unit: 'ha' },
  { label: 'Yield', value: '128', unit: 'kg', tone: 'ok' },
  { label: 'Alerts', value: '3', tone: 'danger' },
]

describe('SStatStrip', () => {
  it('renders one labelled figure per stat', () => {
    const wrapper = mount(SStatStrip, { props: { stats: STATS } })
    expect(wrapper.find('dl').attributes('aria-label')).toBe('Key figures')
    expect(wrapper.findAll('.s-stat-strip__item')).toHaveLength(3)
    expect(wrapper.findAll('.s-mono-label').map((n) => n.text())).toEqual([
      'Area',
      'Yield',
      'Alerts',
    ])
  })

  it('renders the display numeral and the inline unit suffix', () => {
    const wrapper = mount(SStatStrip, { props: { stats: STATS } })
    expect(wrapper.findAll('.s-display-number').map((n) => n.text())).toEqual(['12', '128', '3'])
    expect(wrapper.findAll('.s-display-unit').map((n) => n.text())).toEqual(['ha', 'kg'])
  })

  it('renders a status dot only for toned stats', () => {
    const wrapper = mount(SStatStrip, { props: { stats: STATS } })
    const dots = wrapper.findAll('.s-stat-strip__dot')
    expect(dots).toHaveLength(2)
    expect(dots[0]?.classes()).toContain('is-ok')
    expect(dots[1]?.classes()).toContain('is-danger')
  })

  it('exposes the figures as a description list', () => {
    const wrapper = mount(SStatStrip, { props: { stats: STATS } })
    expect(wrapper.findAll('dt')).toHaveLength(3)
    expect(wrapper.findAll('dd')).toHaveLength(3)
  })

  it('honours an explicit group label', () => {
    const wrapper = mount(SStatStrip, { props: { stats: STATS, label: 'Summary' } })
    expect(wrapper.find('dl').attributes('aria-label')).toBe('Summary')
  })
})
