import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import SFilterChips from '../src/components/SFilterChips.vue'
import type { SFilterChip } from '../src/types'

const CHIPS: SFilterChip[] = [
  { value: 'active', label: 'Active', count: 12 },
  { value: 'draft', label: 'Draft' },
  { value: 'archived', label: 'Archived', disabled: true },
]

describe('SFilterChips', () => {
  it('renders chips as toggle buttons in a labelled group', () => {
    const wrapper = mount(SFilterChips, {
      props: { chips: CHIPS, modelValue: ['active'] },
    })
    expect(wrapper.find('[role="group"]').attributes('aria-label')).toBe('Filters')
    const buttons = wrapper.findAll('button')
    expect(buttons).toHaveLength(3)
    expect(buttons[0]?.attributes('aria-pressed')).toBe('true')
    expect(buttons[1]?.attributes('aria-pressed')).toBe('false')
  })

  it('shows the real match count as a chip suffix', () => {
    const wrapper = mount(SFilterChips, {
      props: { chips: CHIPS, modelValue: [] },
    })
    expect(wrapper.find('.s-filter-chip__count').text()).toBe('12')
    expect(wrapper.findAll('.s-filter-chip__count')).toHaveLength(1)
  })

  it('adds and removes values in multi-select mode', async () => {
    const wrapper = mount(SFilterChips, {
      props: { chips: CHIPS, modelValue: ['active'] },
    })
    await wrapper.findAll('button')[1]?.trigger('click')
    expect(wrapper.emitted('update:modelValue')).toEqual([[['active', 'draft']]])

    await wrapper.findAll('button')[0]?.trigger('click')
    expect(wrapper.emitted('update:modelValue')).toEqual([
      [['active', 'draft']],
      [[]],
    ])
  })

  it('keeps a single selection when `single` is set', async () => {
    const wrapper = mount(SFilterChips, {
      props: { chips: CHIPS, modelValue: ['active'], single: true },
    })
    await wrapper.findAll('button')[1]?.trigger('click')
    expect(wrapper.emitted('update:modelValue')).toEqual([[['draft']]])
  })

  it('ignores clicks on disabled chips or when disabled', async () => {
    const wrapper = mount(SFilterChips, { props: { chips: CHIPS, modelValue: [] } })
    await wrapper.findAll('button')[2]?.trigger('click')
    expect(wrapper.emitted('update:modelValue')).toBeUndefined()

    const off = mount(SFilterChips, { props: { chips: CHIPS, modelValue: [], disabled: true } })
    await off.findAll('button')[0]?.trigger('click')
    expect(off.emitted('update:modelValue')).toBeUndefined()
  })

  it('marks the active pill with the active class', () => {
    const wrapper = mount(SFilterChips, {
      props: { chips: CHIPS, modelValue: ['draft'] },
    })
    expect(wrapper.findAll('button')[1]?.classes()).toContain('is-active')
    expect(wrapper.findAll('button')[0]?.classes()).not.toContain('is-active')
  })
})
