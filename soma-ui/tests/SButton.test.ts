import { describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import SButton from '../src/components/SButton.vue'

describe('SButton', () => {
  it('renders its label with the primary/md defaults', () => {
    const wrapper = mount(SButton, { slots: { default: 'Save' } })
    expect(wrapper.text()).toBe('Save')
    expect(wrapper.classes()).toContain('s-button--primary')
    expect(wrapper.classes()).toContain('s-button--md')
    expect(wrapper.attributes('type')).toBe('button')
  })

  it('applies variant and size classes', () => {
    const wrapper = mount(SButton, {
      props: { variant: 'danger', size: 'sm', type: 'submit' },
      slots: { default: 'Delete' },
    })
    expect(wrapper.classes()).toContain('s-button--danger')
    expect(wrapper.classes()).toContain('s-button--sm')
    expect(wrapper.attributes('type')).toBe('submit')
  })

  it('forwards clicks while enabled', async () => {
    const onClick = vi.fn()
    const wrapper = mount(SButton, {
      props: { onClick },
      slots: { default: 'Go' },
    })
    await wrapper.trigger('click')
    expect(onClick).toHaveBeenCalledTimes(1)
  })

  it('does not fire clicks while disabled', async () => {
    const onClick = vi.fn()
    const wrapper = mount(SButton, {
      props: { disabled: true, onClick },
      slots: { default: 'Go' },
    })
    await wrapper.trigger('click')
    expect(wrapper.attributes('disabled')).toBeDefined()
    expect(onClick).not.toHaveBeenCalled()
  })

  it('disables, shows a spinner and marks aria-busy while loading', async () => {
    const onClick = vi.fn()
    const wrapper = mount(SButton, {
      props: { loading: true, onClick },
      slots: { default: 'Saving' },
    })
    expect(wrapper.attributes('disabled')).toBeDefined()
    expect(wrapper.attributes('aria-busy')).toBe('true')
    expect(wrapper.find('.s-button__spinner').exists()).toBe(true)
    await wrapper.trigger('click')
    expect(onClick).not.toHaveBeenCalled()
  })

  it('renders the icon slot as decorative and hides it while loading', () => {
    const wrapper = mount(SButton, {
      slots: { default: 'Add', icon: '<svg data-test="icon"></svg>' },
    })
    const icon = wrapper.find('[data-test="icon"]')
    expect(icon.exists()).toBe(true)
    expect(wrapper.find('.s-button__icon').attributes('aria-hidden')).toBe('true')

    const loading = mount(SButton, {
      props: { loading: true },
      slots: { default: 'Add', icon: '<svg data-test="icon"></svg>' },
    })
    expect(loading.find('[data-test="icon"]').exists()).toBe(false)
    expect(loading.find('.s-button__spinner').exists()).toBe(true)
  })

  it('renders icon-only buttons without a label span', () => {
    const wrapper = mount(SButton, {
      slots: { icon: '<svg data-test="icon"></svg>' },
      attrs: { 'aria-label': 'Close' },
    })
    expect(wrapper.find('.s-button__label').exists()).toBe(false)
    expect(wrapper.attributes('aria-label')).toBe('Close')
  })
})

describe('SButton — hero CTA variant (§2.2)', () => {
  it('renders the hero-band CTA recipe classes', () => {
    const wrapper = mount(SButton, {
      props: { variant: 'cta' },
      slots: { default: 'Start setup' },
    })
    expect(wrapper.classes()).toContain('s-button--cta')
    // Pill geometry and the primary brand recipe are shared classes.
    expect(wrapper.classes()).toContain('s-button')
  })

  it('stays a normal button semantically: type, disabled and loading', async () => {
    const wrapper = mount(SButton, {
      props: { variant: 'cta', type: 'submit', loading: true },
      slots: { default: 'Start setup' },
    })
    expect(wrapper.attributes('type')).toBe('submit')
    expect(wrapper.attributes('disabled')).toBeDefined()
    expect(wrapper.attributes('aria-busy')).toBe('true')
    expect(wrapper.find('.s-button__spinner').exists()).toBe(true)
    await wrapper.trigger('click')
    expect(wrapper.emitted('click')).toBeUndefined()
  })
})
