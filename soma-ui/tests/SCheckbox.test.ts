import { describe, expect, it } from 'vitest'
import { mount, type VueWrapper } from '@vue/test-utils'
import SCheckbox from '../src/components/SCheckbox.vue'

function inputOf(wrapper: VueWrapper) {
  return wrapper.find('input[type="checkbox"]').element as HTMLInputElement
}

describe('SCheckbox', () => {
  it('renders the label and wires it to the native input', () => {
    const wrapper = mount(SCheckbox, { props: { modelValue: false, label: 'Cannabis' } })
    const input = wrapper.find('input[type="checkbox"]')
    expect(wrapper.find('.s-checkbox__label').text()).toBe('Cannabis')
    // The label element associates the text; no manual ARIA needed.
    expect(wrapper.element.tagName).toBe('LABEL')
    expect(input.attributes('type')).toBe('checkbox')
  })

  it('reflects and emits the checked state', async () => {
    const wrapper = mount(SCheckbox, { props: { modelValue: false, label: 'Cannabis' } })
    const input = wrapper.find('input[type="checkbox"]')
    expect(inputOf(wrapper).checked).toBe(false)
    expect(wrapper.classes()).not.toContain('is-checked')

    // User toggle: the browser flips `checked` and fires `change`.
    inputOf(wrapper).checked = true
    await input.trigger('change')
    expect(wrapper.emitted('update:modelValue')).toEqual([[true]])

    await wrapper.setProps({ modelValue: true })
    expect(inputOf(wrapper).checked).toBe(true)
    expect(wrapper.classes()).toContain('is-checked')
  })

  it('supports the indeterminate tri-state', async () => {
    const wrapper = mount(SCheckbox, {
      props: { modelValue: true, label: 'Rows', indeterminate: true },
    })
    expect(inputOf(wrapper).indeterminate).toBe(true)
    expect(wrapper.classes()).toContain('is-indeterminate')

    await wrapper.setProps({ indeterminate: false })
    expect(inputOf(wrapper).indeterminate).toBe(false)
  })

  it('renders the hint and links it via aria-describedby', () => {
    const wrapper = mount(SCheckbox, {
      props: { modelValue: false, label: 'Cannabis', hint: 'AM 003-2025 gate' },
    })
    const hint = wrapper.find('.s-checkbox__hint')
    expect(hint.text()).toBe('AM 003-2025 gate')
    expect(wrapper.find('input').attributes('aria-describedby')).toBe(hint.attributes('id'))
  })

  it('ignores interaction and marks itself while disabled', () => {
    const wrapper = mount(SCheckbox, {
      props: { modelValue: false, label: 'Cannabis', disabled: true },
    })
    expect(inputOf(wrapper).disabled).toBe(true)
    expect(wrapper.classes()).toContain('is-disabled')
  })

  it('marks the error state', () => {
    const wrapper = mount(SCheckbox, {
      props: { modelValue: false, label: 'Cannabis', invalid: true },
    })
    expect(wrapper.classes()).toContain('is-invalid')
    expect(wrapper.find('input').attributes('aria-invalid')).toBe('true')
  })

  it('carries name and value for form posts', () => {
    const wrapper = mount(SCheckbox, {
      props: { modelValue: true, label: 'Cannabis', name: 'features', value: 'cannabis' },
    })
    expect(inputOf(wrapper).name).toBe('features')
    expect(inputOf(wrapper).value).toBe('cannabis')
  })
})
