import { describe, expect, it } from 'vitest'
import { mount, type VueWrapper } from '@vue/test-utils'
import SToggle from '../src/components/SToggle.vue'

function inputOf(wrapper: VueWrapper) {
  return wrapper.find('input').element as HTMLInputElement
}

describe('SToggle', () => {
  it('is a labelled switch backed by a native checkbox', () => {
    const wrapper = mount(SToggle, { props: { modelValue: false, label: 'Notifications' } })
    const input = wrapper.find('input')
    expect(input.attributes('role')).toBe('switch')
    expect(input.attributes('type')).toBe('checkbox')
    expect(wrapper.find('.s-toggle__label').text()).toBe('Notifications')
    expect(wrapper.element.tagName).toBe('LABEL')
  })

  it('reflects and emits the on/off state', async () => {
    const wrapper = mount(SToggle, { props: { modelValue: false, label: 'Notifications' } })
    const input = wrapper.find('input')
    expect(inputOf(wrapper).checked).toBe(false)
    expect(wrapper.classes()).not.toContain('is-on')

    // User toggle: the browser flips `checked` and fires `change`.
    inputOf(wrapper).checked = true
    await input.trigger('change')
    expect(wrapper.emitted('update:modelValue')).toEqual([[true]])

    await wrapper.setProps({ modelValue: true })
    expect(inputOf(wrapper).checked).toBe(true)
    expect(wrapper.classes()).toContain('is-on')
  })

  it('slides the knob with the on state', async () => {
    const wrapper = mount(SToggle, { props: { modelValue: true, label: 'Notifications' } })
    expect(wrapper.find('.s-toggle__knob').exists()).toBe(true)
    expect(wrapper.find('.s-toggle__track').exists()).toBe(true)
    expect(wrapper.classes()).toContain('is-on')
  })

  it('renders the hint and links it via aria-describedby', () => {
    const wrapper = mount(SToggle, {
      props: { modelValue: true, label: 'Notifications', hint: 'Email + push' },
    })
    const hint = wrapper.find('.s-toggle__hint')
    expect(hint.text()).toBe('Email + push')
    expect(wrapper.find('input').attributes('aria-describedby')).toBe(hint.attributes('id'))
  })

  it('locks itself while disabled', () => {
    const wrapper = mount(SToggle, {
      props: { modelValue: false, label: 'Notifications', disabled: true },
    })
    expect(inputOf(wrapper).disabled).toBe(true)
    expect(wrapper.classes()).toContain('is-disabled')
  })

  it('marks the error state', () => {
    const wrapper = mount(SToggle, {
      props: { modelValue: false, label: 'Notifications', invalid: true },
    })
    expect(wrapper.classes()).toContain('is-invalid')
    expect(wrapper.find('input').attributes('aria-invalid')).toBe('true')
  })
})
