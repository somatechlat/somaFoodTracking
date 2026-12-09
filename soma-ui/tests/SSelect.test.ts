import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import SSelect from '../src/components/SSelect.vue'
import type { SOption } from '../src/types'

const OPTIONS: SOption[] = [
  { value: 1, label: 'One' },
  { value: 'two', label: 'Two' },
  { value: 3, label: 'Three', disabled: true },
]

describe('SSelect', () => {
  it('renders options, placeholder and keeps typed values', async () => {
    const wrapper = mount(SSelect, {
      props: { options: OPTIONS, modelValue: 1 },
    })
    const select = wrapper.find('select')
    const options = wrapper.findAll('option')
    // placeholder + 3 options
    expect(options).toHaveLength(4)
    expect(options[0]?.text()).toBe('Select…')
    expect((select.element as HTMLSelectElement).value).toBe('1')

    await select.setValue('two')
    expect(wrapper.emitted('update:modelValue')).toEqual([['two']])
  })

  it('emits numbers for numeric option values', async () => {
    const wrapper = mount(SSelect, { props: { options: OPTIONS } })
    const select = wrapper.find('select')
    select.element.value = '1'
    await select.trigger('change')
    expect(wrapper.emitted('update:modelValue')).toEqual([[1]])
  })

  it('emits null when the placeholder is selected', async () => {
    const wrapper = mount(SSelect, {
      props: { options: OPTIONS, modelValue: 'two', placeholder: 'Choose one' },
    })
    expect(wrapper.findAll('option')[0]?.text()).toBe('Choose one')
    const select = wrapper.find('select')
    select.element.value = ''
    await select.trigger('change')
    expect(wrapper.emitted('update:modelValue')).toEqual([[null]])
  })

  it('renders disabled options from the config', () => {
    const wrapper = mount(SSelect, { props: { options: OPTIONS } })
    const disabledOption = wrapper.findAll('option')[3]
    expect(disabledOption?.attributes('disabled')).toBeDefined()
  })

  it('falls back to string values for slotted options', async () => {
    const wrapper = mount(SSelect, {
      slots: { default: '<option value="a">A</option>' },
    })
    const select = wrapper.find('select')
    select.element.value = 'a'
    await select.trigger('change')
    expect(wrapper.emitted('update:modelValue')).toEqual([['a']])
  })

  it('applies invalid and disabled state', () => {
    const wrapper = mount(SSelect, {
      props: { options: OPTIONS, invalid: true, disabled: true },
    })
    const select = wrapper.find('select')
    expect(select.attributes('aria-invalid')).toBe('true')
    expect(select.classes()).toContain('is-invalid')
    expect(select.attributes('disabled')).toBeDefined()
  })
})
