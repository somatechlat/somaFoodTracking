import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import STextarea from '../src/components/STextarea.vue'

describe('STextarea', () => {
  it('renders the model value and emits typed input', async () => {
    const wrapper = mount(STextarea, { props: { modelValue: 'notes' } })
    const textarea = wrapper.find('textarea')
    expect((textarea.element as HTMLTextAreaElement).value).toBe('notes')

    await textarea.setValue('more notes')
    expect(wrapper.emitted('update:modelValue')).toEqual([['more notes']])
  })

  it('defaults to 3 rows and accepts a rows prop', () => {
    const def = mount(STextarea)
    expect(def.find('textarea').attributes('rows')).toBe('3')

    const custom = mount(STextarea, { props: { rows: 8 } })
    expect(custom.find('textarea').attributes('rows')).toBe('8')
  })

  it('supports placeholder and disabled', () => {
    const wrapper = mount(STextarea, {
      props: { placeholder: 'Describe the issue', disabled: true },
    })
    const textarea = wrapper.find('textarea')
    expect(textarea.attributes('placeholder')).toBe('Describe the issue')
    expect(textarea.attributes('disabled')).toBeDefined()
  })

  it('marks aria-invalid and the invalid class', () => {
    const wrapper = mount(STextarea, { props: { invalid: true } })
    const textarea = wrapper.find('textarea')
    expect(textarea.attributes('aria-invalid')).toBe('true')
    expect(textarea.classes()).toContain('is-invalid')
  })
})
