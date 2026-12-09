import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import SSectionLabel from '../src/components/SSectionLabel.vue'

describe('SSectionLabel', () => {
  it('renders the brand rule and the label', () => {
    const wrapper = mount(SSectionLabel, { props: { label: 'Operations' } })
    expect(wrapper.find('.s-section-label__rule').exists()).toBe(true)
    expect(wrapper.find('.s-section-label__rule').attributes('aria-hidden')).toBe('true')
    expect(wrapper.find('.s-section-label').text()).toBe('Operations')
  })

  it('renders a heading by default and honours the `as` prop', () => {
    const heading = mount(SSectionLabel, { props: { label: 'A' } })
    expect(heading.find('h2').exists()).toBe(true)

    const paragraph = mount(SSectionLabel, { props: { label: 'A', as: 'p' } })
    expect(paragraph.find('h2').exists()).toBe(false)
    expect(paragraph.find('p').exists()).toBe(true)
  })

  it('prefers the default slot over the label prop', () => {
    const wrapper = mount(SSectionLabel, {
      props: { label: 'Prop' },
      slots: { default: '<em>Slot</em>' },
    })
    expect(wrapper.find('.s-section-label em').text()).toBe('Slot')
    expect(wrapper.text()).not.toContain('Prop')
  })
})
