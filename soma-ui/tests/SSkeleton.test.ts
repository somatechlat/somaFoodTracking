import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import SSkeleton from '../src/components/SSkeleton.vue'

describe('SSkeleton', () => {
  it('renders a decorative placeholder hidden from assistive tech by default', () => {
    const wrapper = mount(SSkeleton)
    expect(wrapper.attributes('aria-hidden')).toBe('true')
    expect(wrapper.attributes('role')).toBeUndefined()
  })

  it('announces "Loading…" with role=status when announce is set', () => {
    const wrapper = mount(SSkeleton, { props: { announce: true } })
    expect(wrapper.attributes('role')).toBe('status')
    expect(wrapper.find('.sr-only').text()).toBe('Loading…')
  })

  it('uses a custom announcement label when provided', () => {
    const wrapper = mount(SSkeleton, { props: { announce: true, label: 'Cargando filas' } })
    expect(wrapper.find('.sr-only').text()).toBe('Cargando filas')
  })

  it('normalizes numeric width/height to px and keeps string values', () => {
    const numeric = mount(SSkeleton, { props: { width: 120, height: 24 } })
    expect(numeric.attributes('style')).toContain('width: 120px')
    expect(numeric.attributes('style')).toContain('height: 24px')

    const string = mount(SSkeleton, { props: { width: '60%', height: '12px' } })
    expect(string.attributes('style')).toContain('width: 60%')
    expect(string.attributes('style')).toContain('height: 12px')
  })

  it('falls back to full width and 16px height', () => {
    const wrapper = mount(SSkeleton)
    expect(wrapper.attributes('style')).toContain('width: 100%')
    expect(wrapper.attributes('style')).toContain('height: 16px')
  })

  it('maps the radius prop to the §2.1 radius tokens', () => {
    const full = mount(SSkeleton, { props: { radius: 'full' } })
    expect(full.attributes('style')).toContain('border-radius: var(--sft-radius-full)')
    const md = mount(SSkeleton, { props: { radius: 'md' } })
    expect(md.attributes('style')).toContain('border-radius: var(--sft-radius-input)')
    const sm = mount(SSkeleton, { props: { radius: 'sm' } })
    expect(sm.attributes('style')).toContain('border-radius: var(--sft-radius-inner)')
  })
})
