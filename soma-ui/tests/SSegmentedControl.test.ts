import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import { h } from 'vue'
import SSegmentedControl from '../src/components/SSegmentedControl.vue'
import type { SSegment } from '../src/types'

const OPTIONS: SSegment[] = [
  { value: 'day', label: 'Day', tone: 'ok' },
  { value: 'week', label: 'Week' },
  { value: 'month', label: 'Month', disabled: true },
]

describe('SSegmentedControl', () => {
  it('renders every option as a radio inside a labelled radiogroup', () => {
    const wrapper = mount(SSegmentedControl, {
      props: { options: OPTIONS, modelValue: 'day' },
    })
    expect(wrapper.find('[role="radiogroup"]').attributes('aria-label')).toBe('Options')
    const radios = wrapper.findAll('[role="radio"]')
    expect(radios.map((r) => r.text())).toEqual(['Day', 'Week', 'Month'])
    expect(radios[0]?.attributes('aria-checked')).toBe('true')
    expect(radios[1]?.attributes('aria-checked')).toBe('false')
  })

  it('renders the tone dot only for toned options', () => {
    const wrapper = mount(SSegmentedControl, {
      props: { options: OPTIONS, modelValue: 'day' },
    })
    expect(wrapper.findAll('.s-segmented__dot')).toHaveLength(1)
    expect(wrapper.find('.s-segmented__dot').classes()).toContain('is-ok')
  })

  it('positions the sliding pill at the selected index', () => {
    const wrapper = mount(SSegmentedControl, {
      props: { options: OPTIONS, modelValue: 'week' },
    })
    const style = wrapper.find('[role="radiogroup"]').attributes('style') ?? ''
    expect(style).toContain('--sft-active-index: 1')
    expect(style).toContain('--sft-segment-count: 3')
  })

  it('emits the selected value and skips disabled options', async () => {
    const wrapper = mount(SSegmentedControl, {
      props: { options: OPTIONS, modelValue: 'day' },
    })
    await wrapper.findAll('[role="radio"]')[2]?.trigger('click')
    expect(wrapper.emitted('update:modelValue')).toBeUndefined()

    await wrapper.findAll('[role="radio"]')[1]?.trigger('click')
    expect(wrapper.emitted('update:modelValue')).toEqual([['week']])
  })

  it('moves the selection with arrow keys', async () => {
    const wrapper = mount(SSegmentedControl, {
      props: { options: OPTIONS, modelValue: 'day' },
    })
    await wrapper.find('[role="radiogroup"]').trigger('keydown', { key: 'ArrowRight' })
    expect(wrapper.emitted('update:modelValue')).toEqual([['week']])
  })

  it('renders the scoped icon slot with option and active context', () => {
    const wrapper = mount(SSegmentedControl, {
      props: {
        options: [
          { value: 'grid', label: 'Grid' },
          { value: 'list', label: 'List' },
        ],
        modelValue: 'grid',
      },
      slots: {
        // Scoped slots need a render function (string slots lose the props).
        icon: (scope: { option: SSegment; active: boolean }) =>
          h('svg', {
            'data-test': `icon-${scope.option.value}`,
            'data-active': String(scope.active),
          }),
      },
    })
    const icons = wrapper.findAll('[data-test^="icon-"]')
    expect(icons).toHaveLength(2)
    expect(icons[0]?.attributes('data-test')).toBe('icon-grid')
    expect(icons[0]?.attributes('data-active')).toBe('true')
    expect(icons[1]?.attributes('data-active')).toBe('false')
  })

  it('falls back to the first option when the value matches nothing', () => {
    const wrapper = mount(SSegmentedControl, {
      props: { options: OPTIONS, modelValue: 'nope' },
    })
    expect(wrapper.find('[role="radiogroup"]').attributes('style')).toContain(
      '--sft-active-index: 0',
    )
    expect(wrapper.findAll('[role="radio"]')[0]?.attributes('aria-checked')).toBe('false')
  })
})
