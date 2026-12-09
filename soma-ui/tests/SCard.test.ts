import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import SCard from '../src/components/SCard.vue'

describe('SCard', () => {
  it('renders title and subtitle and links the section to its heading', () => {
    const wrapper = mount(SCard, {
      props: { title: 'Farms', subtitle: 'All farms in this tenant' },
      slots: { default: 'Body content' },
    })
    const title = wrapper.find('.s-card__title')
    expect(title.text()).toBe('Farms')
    expect(wrapper.find('.s-card__subtitle').text()).toBe('All farms in this tenant')
    expect(wrapper.find('section').attributes('aria-labelledby')).toBe(title.attributes('id'))
    expect(wrapper.find('.s-card__body').text()).toBe('Body content')
  })

  it('renders the footer prop and footer slot', () => {
    const propFooter = mount(SCard, { props: { footer: 'Last sync: today' } })
    expect(propFooter.find('.s-card__footer').text()).toBe('Last sync: today')

    const slotFooter = mount(SCard, {
      slots: { footer: '<button>Save</button>' },
    })
    expect(slotFooter.find('.s-card__footer button').text()).toBe('Save')
  })

  it('omits header and footer when nothing is provided', () => {
    const wrapper = mount(SCard, { slots: { default: 'Only body' } })
    expect(wrapper.find('.s-card__header').exists()).toBe(false)
    expect(wrapper.find('.s-card__footer').exists()).toBe(false)
    expect(wrapper.find('section').attributes('aria-labelledby')).toBeUndefined()
  })

  it('supports a custom header slot and marks the header layout class', () => {
    const wrapper = mount(SCard, {
      slots: { header: '<h2 data-test="custom">Custom</h2>' },
    })
    expect(wrapper.find('[data-test="custom"]').text()).toBe('Custom')
    expect(wrapper.find('.s-card__title').exists()).toBe(false)
    expect(wrapper.classes()).toContain('has-header')
  })
})
