import { describe, expect, it, vi } from 'vitest'
import { defineComponent, h, ref } from 'vue'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import SCombobox from '../src/components/SCombobox.vue'
import type { SOption } from '../src/types'

const OPTIONS: SOption[] = [
  { value: 1, label: 'Apple' },
  { value: 2, label: 'Banana' },
  { value: 3, label: 'Cherry' },
  { value: 4, label: 'Avocado', disabled: true },
]

function optionsLabels(wrapper: VueWrapper): string[] {
  return wrapper.findAll('[role="option"]').map((li) => li.text())
}

function activeOption(wrapper: VueWrapper) {
  return wrapper.find('li.is-active')
}

describe('SCombobox — rendering', () => {
  it('renders a closed combobox with placeholder and full ARIA wiring', () => {
    const wrapper = mount(SCombobox, {
      props: { options: OPTIONS, placeholder: 'Pick a fruit' },
    })
    const input = wrapper.find('input')
    expect(input.attributes('role')).toBe('combobox')
    expect(input.attributes('placeholder')).toBe('Pick a fruit')
    expect(input.attributes('aria-expanded')).toBe('false')
    expect(input.attributes('aria-autocomplete')).toBe('list')
    expect(input.attributes('aria-haspopup')).toBe('listbox')
    expect(input.attributes('aria-controls')).toBeTruthy()
    expect(wrapper.find('[role="listbox"]').exists()).toBe(false)
  })

  it('shows the label of the current model value', () => {
    const wrapper = mount(SCombobox, {
      props: { options: OPTIONS, modelValue: 2 },
    })
    expect((wrapper.find('input').element as HTMLInputElement).value).toBe('Banana')
  })

  it('resolves the label for an external model value through async loadOptions', async () => {
    const loadOptions = vi.fn(async () => OPTIONS)
    const wrapper = mount(SCombobox, {
      props: { modelValue: 3, loadOptions },
    })
    expect((wrapper.find('input').element as HTMLInputElement).value).toBe('')
    await flushPromises()
    expect(loadOptions).toHaveBeenCalledWith('')
    expect((wrapper.find('input').element as HTMLInputElement).value).toBe('Cherry')
  })

  it('marks the selected option with aria-selected', async () => {
    const wrapper = mount(SCombobox, {
      props: { options: OPTIONS, modelValue: 2 },
    })
    await wrapper.find('input').trigger('keydown', { key: 'ArrowDown' })
    const selected = wrapper.findAll('[role="option"]').filter((li) => li.attributes('aria-selected') === 'true')
    expect(selected).toHaveLength(1)
    expect(selected[0]?.text()).toBe('Banana')
  })
})

describe('SCombobox — keyboard navigation', () => {
  it('ArrowDown opens the listbox and highlights the first enabled option', async () => {
    const wrapper = mount(SCombobox, { props: { options: OPTIONS } })
    const input = wrapper.find('input')
    await input.trigger('keydown', { key: 'ArrowDown' })

    expect(input.attributes('aria-expanded')).toBe('true')
    const listbox = wrapper.find('[role="listbox"]')
    expect(listbox.exists()).toBe(true)
    expect(listbox.attributes('id')).toBe(input.attributes('aria-controls'))
    expect(optionsLabels(wrapper)).toEqual(['Apple', 'Banana', 'Cherry', 'Avocado'])

    const active = activeOption(wrapper)
    expect(active.text()).toBe('Apple')
    expect(input.attributes('aria-activedescendant')).toBe(active.attributes('id'))
  })

  it('ArrowDown/ArrowUp move the active option and skip disabled options', async () => {
    const wrapper = mount(SCombobox, { props: { options: OPTIONS } })
    const input = wrapper.find('input')
    await input.trigger('keydown', { key: 'ArrowDown' }) // Apple
    await input.trigger('keydown', { key: 'ArrowDown' }) // Banana
    expect(activeOption(wrapper).text()).toBe('Banana')

    await input.trigger('keydown', { key: 'ArrowDown' }) // Cherry
    expect(activeOption(wrapper).text()).toBe('Cherry')

    // Avocado is disabled: the next ArrowDown clamps on Cherry.
    await input.trigger('keydown', { key: 'ArrowDown' })
    expect(activeOption(wrapper).text()).toBe('Cherry')

    await input.trigger('keydown', { key: 'ArrowUp' })
    expect(activeOption(wrapper).text()).toBe('Banana')
  })

  it('Home and End jump to the first and last enabled options', async () => {
    const wrapper = mount(SCombobox, { props: { options: OPTIONS } })
    const input = wrapper.find('input')
    await input.trigger('keydown', { key: 'ArrowDown' })
    await input.trigger('keydown', { key: 'End' })
    expect(activeOption(wrapper).text()).toBe('Cherry') // Avocado is disabled
    await input.trigger('keydown', { key: 'Home' })
    expect(activeOption(wrapper).text()).toBe('Apple')
  })

  it('Enter selects the active option, emits a typed value and shows its label', async () => {
    const wrapper = mount(SCombobox, { props: { options: OPTIONS } })
    const input = wrapper.find('input')
    await input.trigger('keydown', { key: 'ArrowDown' }) // Apple
    await input.trigger('keydown', { key: 'ArrowDown' }) // Banana
    await input.trigger('keydown', { key: 'Enter' })

    expect(wrapper.emitted('update:modelValue')).toEqual([[2]])
    expect((wrapper.find('input').element as HTMLInputElement).value).toBe('Banana')
    expect(wrapper.find('[role="listbox"]').exists()).toBe(false)
  })

  it('auto-highlights the first match while typing so Enter selects it', async () => {
    const wrapper = mount(SCombobox, { props: { options: OPTIONS } })
    const input = wrapper.find('input')
    await input.setValue('ban')
    await input.trigger('keydown', { key: 'Enter' })
    expect(wrapper.emitted('update:modelValue')).toEqual([[2]])
  })

  it('filters static options as the user types', async () => {
    const wrapper = mount(SCombobox, { props: { options: OPTIONS } })
    const input = wrapper.find('input')
    await input.setValue('an')
    expect(optionsLabels(wrapper)).toEqual(['Banana'])
    await input.setValue('')
    expect(optionsLabels(wrapper)).toEqual(['Apple', 'Banana', 'Cherry', 'Avocado'])
  })

  it('Escape closes the popup and restores the selected label', async () => {
    const wrapper = mount(SCombobox, { props: { options: OPTIONS, modelValue: 1 } })
    const input = wrapper.find('input')
    await input.setValue('ban')
    expect(wrapper.find('[role="listbox"]').exists()).toBe(true)

    await input.trigger('keydown', { key: 'Escape' })
    expect(wrapper.find('[role="listbox"]').exists()).toBe(false)
    expect(input.attributes('aria-expanded')).toBe('false')
    expect((input.element as HTMLInputElement).value).toBe('Apple')
  })

  it('Tab closes the popup without selecting', async () => {
    const wrapper = mount(SCombobox, { props: { options: OPTIONS } })
    const input = wrapper.find('input')
    await input.trigger('keydown', { key: 'ArrowDown' })
    await input.trigger('keydown', { key: 'Tab' })
    expect(wrapper.find('[role="listbox"]').exists()).toBe(false)
    expect(wrapper.emitted('update:modelValue')).toBeUndefined()
  })

  it('Alt+ArrowUp closes an open popup', async () => {
    const wrapper = mount(SCombobox, { props: { options: OPTIONS } })
    const input = wrapper.find('input')
    await input.trigger('keydown', { key: 'ArrowDown' })
    await input.trigger('keydown', { key: 'ArrowUp', altKey: true })
    expect(wrapper.find('[role="listbox"]').exists()).toBe(false)
  })
})

describe('SCombobox — mouse interaction', () => {
  it('clicking the input opens the popup and clicking an option selects it', async () => {
    const wrapper = mount(SCombobox, { props: { options: OPTIONS } })
    const input = wrapper.find('input')
    await input.trigger('click')
    expect(wrapper.find('[role="listbox"]').exists()).toBe(true)

    const cherry = wrapper.findAll('[role="option"]')[2]
    expect(cherry?.text()).toBe('Cherry')
    await cherry?.trigger('click')
    expect(wrapper.emitted('update:modelValue')).toEqual([[3]])
  })

  it('ignores clicks on disabled options', async () => {
    const wrapper = mount(SCombobox, { props: { options: OPTIONS } })
    await wrapper.find('input').trigger('click')
    const avocado = wrapper.findAll('[role="option"]')[3]
    await avocado?.trigger('click')
    expect(wrapper.emitted('update:modelValue')).toBeUndefined()
  })

  it('closes when clicking outside', async () => {
    const wrapper = mount(SCombobox, { props: { options: OPTIONS } })
    await wrapper.find('input').trigger('click')
    expect(wrapper.find('[role="listbox"]').exists()).toBe(true)

    document.body.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }))
    await wrapper.vm.$nextTick()
    expect(wrapper.find('[role="listbox"]').exists()).toBe(false)
  })

  it('shows the clear button when clearable and clears the value', async () => {
    const value = ref<string | number | null>(1)
    const wrapper = mount(
      defineComponent({
        setup() {
          return () =>
            h(SCombobox, {
              options: OPTIONS,
              clearable: true,
              modelValue: value.value,
              'onUpdate:modelValue': (next: string | number | null) => (value.value = next),
            })
        },
      }),
    )
    const clear = wrapper.find('.s-combobox__clear')
    expect(clear.exists()).toBe(true)
    expect(clear.attributes('aria-label')).toBe('Clear')

    await clear.trigger('click')
    expect(value.value).toBeNull()
    expect((wrapper.find('input').element as HTMLInputElement).value).toBe('')
    expect(wrapper.find('.s-combobox__clear').exists()).toBe(false)
  })

  it('hides the clear button when not clearable or disabled', () => {
    const notClearable = mount(SCombobox, { props: { options: OPTIONS, modelValue: 1 } })
    expect(notClearable.find('.s-combobox__clear').exists()).toBe(false)

    const disabled = mount(SCombobox, {
      props: { options: OPTIONS, modelValue: 1, clearable: true, disabled: true },
    })
    expect(disabled.find('.s-combobox__clear').exists()).toBe(false)
  })
})

describe('SCombobox — async loadOptions', () => {
  it('loads options per query and shows the loading state', async () => {
    const resolvers: Array<(options: SOption[]) => void> = []
    const loadOptions = vi.fn(
      (_query: string) =>
        new Promise<SOption[]>((resolve) => {
          resolvers.push(resolve)
        }),
    )
    const wrapper = mount(SCombobox, { props: { loadOptions } })
    const input = wrapper.find('input')

    await input.setValue('ban')
    expect(loadOptions).toHaveBeenCalledWith('ban')
    expect(wrapper.find('.s-combobox__status').text()).toBe('Loading…')
    expect(input.attributes('aria-busy')).toBe('true')

    resolvers[0]?.(OPTIONS.filter((option) => option.label === 'Banana'))
    await flushPromises()
    expect(optionsLabels(wrapper)).toEqual(['Banana'])
    expect(input.attributes('aria-busy')).toBeUndefined()
  })

  it('ignores stale responses that resolve after newer queries', async () => {
    const pending: Array<{ query: string; resolve: (options: SOption[]) => void }> = []
    const loadOptions = vi.fn(
      (query: string) =>
        new Promise<SOption[]>((resolve) => {
          pending.push({ query, resolve })
        }),
    )
    const wrapper = mount(SCombobox, { props: { loadOptions } })
    const input = wrapper.find('input')

    await input.setValue('a')
    await input.setValue('ab')
    expect(pending.map((entry) => entry.query)).toEqual(['a', 'ab'])

    pending[1]?.resolve([{ value: 9, label: 'Latest' }])
    await flushPromises()
    pending[0]?.resolve([{ value: 8, label: 'Stale' }])
    await flushPromises()

    expect(optionsLabels(wrapper)).toEqual(['Latest'])
  })

  it('shows the no-results state when a load returns nothing', async () => {
    const loadOptions = vi.fn(async () => [])
    const wrapper = mount(SCombobox, { props: { loadOptions } })
    await wrapper.find('input').setValue('zzz')
    await flushPromises()
    expect(wrapper.find('.s-combobox__status').text()).toBe('No results')
    expect(wrapper.findAll('[role="option"]')).toHaveLength(0)
  })

  it('shows the no-results state for empty static lists', async () => {
    const wrapper = mount(SCombobox, { props: { options: [] } })
    await wrapper.find('input').trigger('keydown', { key: 'ArrowDown' })
    expect(wrapper.find('.s-combobox__status').text()).toBe('No results')
  })

  it('survives a failing loader with an empty list', async () => {
    const loadOptions = vi.fn(async () => {
      throw new Error('network down')
    })
    const wrapper = mount(SCombobox, { props: { loadOptions } })
    await wrapper.find('input').setValue('x')
    await flushPromises()
    expect(optionsLabels(wrapper)).toEqual([])
    expect(wrapper.find('.s-combobox__status').text()).toBe('No results')
  })
})

describe('SCombobox — disabled and invalid states', () => {
  it('does not open or respond to keys while disabled', async () => {
    const wrapper = mount(SCombobox, {
      props: { options: OPTIONS, disabled: true },
    })
    const input = wrapper.find('input')
    expect(input.attributes('disabled')).toBeDefined()
    await input.trigger('keydown', { key: 'ArrowDown' })
    expect(wrapper.find('[role="listbox"]').exists()).toBe(false)
  })

  it('marks aria-invalid when invalid', () => {
    const wrapper = mount(SCombobox, {
      props: { options: OPTIONS, invalid: true },
    })
    expect(wrapper.find('input').attributes('aria-invalid')).toBe('true')
    expect(wrapper.find('.s-combobox__control').classes()).toContain('is-invalid')
  })
})
