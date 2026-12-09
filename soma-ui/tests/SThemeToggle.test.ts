import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import SThemeToggle from '../src/components/SThemeToggle.vue'
import { createSomaUiI18n, somaUiI18nKey } from '../src/i18n'

describe('SThemeToggle', () => {
  it('renders both themes as radios with the current one checked', () => {
    const wrapper = mount(SThemeToggle, { props: { modelValue: 'dark' } })
    const radios = wrapper.findAll('[role="radio"]')
    expect(radios).toHaveLength(2)
    expect(radios[0]?.attributes('aria-checked')).toBe('true')
    expect(radios[1]?.attributes('aria-checked')).toBe('false')
    expect(radios[0]?.attributes('tabindex')).toBe('0')
    expect(radios[1]?.attributes('tabindex')).toBe('-1')
  })

  it('is a labelled radiogroup and uses translated option labels', () => {
    const wrapper = mount(SThemeToggle, {
      props: { modelValue: 'light' },
      global: { provide: { [somaUiI18nKey]: createSomaUiI18n({ locale: 'es' }) } },
    })
    const group = wrapper.find('[role="radiogroup"]')
    expect(group.attributes('aria-label')).toBe('Tema')
    expect(wrapper.findAll('[role="radio"]')[0]?.text()).toBe('Tema oscuro')
    expect(wrapper.findAll('[role="radio"]')[1]?.text()).toBe('Tema claro')
  })

  it('honours an explicit group label prop', () => {
    const wrapper = mount(SThemeToggle, {
      props: { modelValue: 'dark', label: 'Appearance' },
    })
    expect(wrapper.find('[role="radiogroup"]').attributes('aria-label')).toBe('Appearance')
  })

  it('emits the new theme on selection without touching the DOM theme', () => {
    const wrapper = mount(SThemeToggle, { props: { modelValue: 'dark' } })
    wrapper.findAll('[role="radio"]')[1]?.trigger('click')
    expect(wrapper.emitted('update:modelValue')).toEqual([['light']])
    expect(wrapper.emitted('themeChange')).toEqual([['light']])
    // The component only reports the change; the host applies it.
    expect(document.documentElement.getAttribute('data-theme')).toBeNull()
  })

  it('moves the sliding pill with the active index', () => {
    const dark = mount(SThemeToggle, { props: { modelValue: 'dark' } })
    expect(dark.find('[role="radiogroup"]').attributes('style')).toContain('--sft-active-index: 0')
    const light = mount(SThemeToggle, { props: { modelValue: 'light' } })
    expect(light.find('[role="radiogroup"]').attributes('style')).toContain('--sft-active-index: 1')
  })

  it('switches with arrow keys and ignores clicks while disabled', async () => {
    const disabled = mount(SThemeToggle, { props: { modelValue: 'dark', disabled: true } })
    await disabled.findAll('[role="radio"]')[1]?.trigger('click')
    await disabled.find('[role="radiogroup"]').trigger('keydown', { key: 'ArrowRight' })
    expect(disabled.emitted('update:modelValue')).toBeUndefined()

    const live = mount(SThemeToggle, { props: { modelValue: 'dark' } })
    await live.find('[role="radiogroup"]').trigger('keydown', { key: 'ArrowRight' })
    expect(live.emitted('update:modelValue')).toEqual([['light']])
    // The host applies the emitted theme; the toggle then reads it back.
    await live.setProps({ modelValue: 'light' })
    await live.find('[role="radiogroup"]').trigger('keydown', { key: 'ArrowLeft' })
    expect(live.emitted('update:modelValue')).toEqual([['light'], ['dark']])
  })

  it('renders the moon/sun tray with icon-only pills when asked', async () => {
    const wrapper = mount(SThemeToggle, {
      props: { modelValue: 'dark', iconOnly: true },
    })
    expect(wrapper.find('[role="radiogroup"]').classes()).toContain('is-icon-only')
    // Moon + sun glyphs render; the labels stay as the accessible names.
    expect(wrapper.findAll('svg.s-theme-toggle__icon')).toHaveLength(2)
    for (const text of wrapper.findAll('.s-theme-toggle__text')) {
      expect(text.classes()).toContain('sr-only')
    }
    expect(wrapper.findAll('[role="radio"]')[0]?.text()).toBe('Dark theme')

    await wrapper.findAll('[role="radio"]')[1]?.trigger('click')
    expect(wrapper.emitted('themeChange')).toEqual([['light']])
  })
})
