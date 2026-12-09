import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import SBadge from '../src/components/SBadge.vue'

describe('SBadge', () => {
  it('renders slot content with the neutral tone by default', () => {
    const wrapper = mount(SBadge, { slots: { default: 'Draft' } })
    expect(wrapper.text()).toBe('Draft')
    expect(wrapper.classes()).toContain('s-badge--neutral')
  })

  it('applies the ok, warn and danger tones', () => {
    const tones = ['ok', 'warn', 'danger'] as const
    for (const tone of tones) {
      const wrapper = mount(SBadge, { props: { tone }, slots: { default: tone } })
      expect(wrapper.classes()).toContain(`s-badge--${tone}`)
    }
  })

  it('is an inline span that keeps semantic text', () => {
    const wrapper = mount(SBadge, {
      slots: { default: '<strong>Active</strong>' },
    })
    expect(wrapper.element.tagName).toBe('SPAN')
    expect(wrapper.find('strong').text()).toBe('Active')
  })
})
