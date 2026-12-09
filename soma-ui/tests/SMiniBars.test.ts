import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import SMiniBars from '../src/components/SMiniBars.vue'
import type { SMiniBarItem } from '../src/types'

const ITEMS: SMiniBarItem[] = [
  { label: 'Cherry', value: 30, unit: 'kg', tone: 'accent' },
  { label: 'Potato', value: 90, unit: 'kg' },
  { label: 'Corn', value: 60 },
]

describe('SMiniBars', () => {
  it('renders one row per real item as a list', () => {
    const wrapper = mount(SMiniBars, { props: { items: ITEMS } })
    expect(wrapper.find('ul').exists()).toBe(true)
    expect(wrapper.findAll('li.s-mini-bars__row')).toHaveLength(3)
    expect(wrapper.findAll('.s-mini-bars__label').map((n) => n.text())).toEqual([
      'Cherry',
      'Potato',
      'Corn',
    ])
  })

  it('scales bar widths to the largest value', () => {
    const wrapper = mount(SMiniBars, { props: { items: ITEMS } })
    const widths = wrapper.findAll('.s-mini-bars__bar').map((bar) => bar.attributes('style'))
    expect(widths[0]).toContain('width: 33.33333333333333%')
    expect(widths[1]).toContain('width: 100%')
    expect(widths[2]).toContain('width: 66.66666666666666%')
  })

  it('accentuates only the accent-toned bar', () => {
    const wrapper = mount(SMiniBars, { props: { items: ITEMS } })
    const bars = wrapper.findAll('.s-mini-bars__bar')
    expect(bars[0]?.classes()).toContain('is-accent')
    expect(bars[1]?.classes()).not.toContain('is-accent')
  })

  it('renders the value chip with its muted unit suffix', () => {
    const wrapper = mount(SMiniBars, { props: { items: ITEMS } })
    const chips = wrapper.findAll('.s-mini-bars__chip')
    expect(chips[0]?.find('.s-mini-bars__value').text()).toBe('30')
    expect(chips[0]?.find('.s-mini-bars__unit').text()).toBe('kg')
    expect(chips[1]?.find('.s-mini-bars__unit').text()).toBe('kg')
    expect(chips[2]?.find('.s-mini-bars__unit').exists()).toBe(false)
    expect(chips[2]?.find('.s-mini-bars__value').text()).toBe('60')
  })

  it('summarizes the comparison for assistive tech', () => {
    const wrapper = mount(SMiniBars, { props: { items: ITEMS } })
    expect(wrapper.attributes('aria-label')).toBe('Comparison of 3 items')
  })

  it('honours an explicit label', () => {
    const wrapper = mount(SMiniBars, { props: { items: [], label: 'Crops' } })
    expect(wrapper.attributes('aria-label')).toBe('Crops')
  })
})
