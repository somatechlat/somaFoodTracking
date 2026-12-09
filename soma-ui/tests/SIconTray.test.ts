import { describe, expect, it } from 'vitest'
import { h } from 'vue'
import { mount } from '@vue/test-utils'
import SIconTray from '../src/components/SIconTray.vue'
import type { SIconTrayItem } from '../src/types'

const ITEMS: SIconTrayItem[] = [
  { value: 'grid', label: 'Grid', hint: 'G' },
  { value: 'list', label: 'List' },
  { value: 'map', label: 'Map', disabled: true },
]

describe('SIconTray', () => {
  it('renders a labelled toolbar of actions', () => {
    const wrapper = mount(SIconTray, { props: { items: ITEMS, modelValue: 'grid' } })
    const toolbar = wrapper.find('[role="toolbar"]')
    expect(toolbar.attributes('aria-label')).toBe('Actions')
    expect(wrapper.findAll('button')).toHaveLength(3)
  })

  it('separates items with dividers and keeps the hints', () => {
    const wrapper = mount(SIconTray, { props: { items: ITEMS } })
    expect(wrapper.findAll('.s-icon-tray__divider')).toHaveLength(2)
    expect(wrapper.find('.s-icon-tray__hint').text()).toBe('G')
  })

  it('emits the selected value and skips disabled items', async () => {
    const wrapper = mount(SIconTray, { props: { items: ITEMS, modelValue: 'grid' } })
    await wrapper.findAll('button')[2]?.trigger('click')
    expect(wrapper.emitted('select')).toBeUndefined()

    await wrapper.findAll('button')[1]?.trigger('click')
    expect(wrapper.emitted('select')).toEqual([['list']])
  })

  it('reports pressed state only when controlled', () => {
    const controlled = mount(SIconTray, { props: { items: ITEMS, modelValue: 'grid' } })
    expect(controlled.findAll('button')[0]?.attributes('aria-pressed')).toBe('true')
    expect(controlled.findAll('button')[1]?.attributes('aria-pressed')).toBe('false')

    const uncontrolled = mount(SIconTray, { props: { items: ITEMS } })
    expect(uncontrolled.findAll('button')[0]?.attributes('aria-pressed')).toBeUndefined()
  })

  it('renders custom icons through the scoped slot', () => {
    const wrapper = mount(SIconTray, {
      props: { items: ITEMS },
      slots: {
        icon: (scope: { item: SIconTrayItem; active: boolean }) =>
          h('svg', { 'data-test': `${scope.item.value}-${String(scope.active)}` }),
      },
    })
    expect(wrapper.find('[data-test="grid-false"]').exists()).toBe(true)
    expect(wrapper.findAll('svg[data-test]')).toHaveLength(3)
  })
})
