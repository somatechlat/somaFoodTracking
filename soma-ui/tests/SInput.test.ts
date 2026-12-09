import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import SInput from '../src/components/SInput.vue'

describe('SInput', () => {
  it('renders the model value and emits typed input', async () => {
    const wrapper = mount(SInput, { props: { modelValue: 'hello' } })
    const input = wrapper.find('input')
    expect((input.element as HTMLInputElement).value).toBe('hello')

    await input.setValue('world')
    expect(wrapper.emitted('update:modelValue')).toEqual([['world']])
  })

  it('renders null/undefined model values as empty text', () => {
    const wrapper = mount(SInput, { props: { modelValue: null } })
    expect((wrapper.find('input').element as HTMLInputElement).value).toBe('')
  })

  it('supports placeholder, type, name and disabled', () => {
    const wrapper = mount(SInput, {
      props: {
        placeholder: 'Search…',
        type: 'search',
        name: 'q',
        disabled: true,
      },
    })
    const input = wrapper.find('input')
    expect(input.attributes('placeholder')).toBe('Search…')
    expect(input.attributes('type')).toBe('search')
    expect(input.attributes('name')).toBe('q')
    expect(input.attributes('disabled')).toBeDefined()
  })

  it('marks aria-invalid when the invalid prop is set', () => {
    const wrapper = mount(SInput, { props: { invalid: true } })
    const input = wrapper.find('input')
    expect(input.attributes('aria-invalid')).toBe('true')
    expect(input.classes()).toContain('is-invalid')
  })

  it('uses its own id over the field context and forwards attributes', () => {
    const wrapper = mount(SInput, {
      props: { id: 'custom-id' },
      attrs: { class: 'extra-class', 'aria-label': 'Quantity' },
    })
    const input = wrapper.find('input')
    expect(input.attributes('id')).toBe('custom-id')
    expect(input.attributes('aria-label')).toBe('Quantity')
    expect(input.classes()).toContain('extra-class')
    expect(input.classes()).toContain('s-input')
  })
})
