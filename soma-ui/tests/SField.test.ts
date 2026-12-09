import { describe, expect, it } from 'vitest'
import { h } from 'vue'
import { mount } from '@vue/test-utils'
import SField from '../src/components/SField.vue'
import SInput from '../src/components/SInput.vue'

describe('SField', () => {
  it('labels the wrapped control and wires label for/id', () => {
    const wrapper = mount(SField, {
      props: { label: 'Farm name' },
      slots: { default: SInput },
    })
    const label = wrapper.find('label')
    const input = wrapper.find('input')
    expect(label.text()).toBe('Farm name')
    expect(label.attributes('for')).toBe(input.attributes('id'))
    expect(input.attributes('id')).toBeTruthy()
  })

  it('exposes the generated id through the scoped slot', () => {
    const wrapper = mount(SField, {
      props: { label: 'Plot' },
      slots: {
        default: (scope: { id: string }) => h('input', { id: scope.id }),
      },
    })
    const input = wrapper.find('input')
    expect(input.attributes('id')).toBe(wrapper.find('label').attributes('for'))
  })

  it('honours an explicit `for` id over the generated one', () => {
    const wrapper = mount(SField, {
      props: { label: 'Crop', for: 'crop-control' },
      slots: { default: SInput },
    })
    expect(wrapper.find('input').attributes('id')).toBe('crop-control')
    expect(wrapper.find('label').attributes('for')).toBe('crop-control')
  })

  it('describes the control with the hint id', () => {
    const wrapper = mount(SField, {
      props: { label: 'Area', hint: 'In hectares' },
      slots: { default: SInput },
    })
    const hint = wrapper.find('.s-field__hint')
    const input = wrapper.find('input')
    expect(hint.text()).toBe('In hectares')
    expect(input.attributes('aria-describedby')).toBe(hint.attributes('id'))
    expect(input.attributes('aria-invalid')).toBeUndefined()
  })

  it('replaces the hint with an alert error and marks the control invalid', () => {
    const wrapper = mount(SField, {
      props: { label: 'Area', hint: 'In hectares', error: 'Area is required' },
      slots: { default: SInput },
    })
    expect(wrapper.find('.s-field__hint').exists()).toBe(false)
    const error = wrapper.find('.s-field__error')
    expect(error.text()).toBe('Area is required')
    expect(error.attributes('role')).toBe('alert')
    const input = wrapper.find('input')
    expect(input.attributes('aria-describedby')).toBe(error.attributes('id'))
    expect(input.attributes('aria-invalid')).toBe('true')
  })

  it('works without a label', () => {
    const wrapper = mount(SField, {
      props: { hint: 'Optional' },
      slots: { default: SInput },
    })
    expect(wrapper.find('label').exists()).toBe(false)
    expect(wrapper.find('input').attributes('aria-describedby')).toBe(
      wrapper.find('.s-field__hint').attributes('id'),
    )
  })
})
