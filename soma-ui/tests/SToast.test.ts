import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h, type App, type Plugin } from 'vue'
import { mount } from '@vue/test-utils'
import SToast from '../src/components/SToast.vue'
import {
  createToastStore,
  defaultToastStore,
  toastKey,
  useToast,
  type ToastStore,
} from '../src/components/toast'

function provideStore(store: ToastStore): Plugin[] {
  return [
    {
      install: (app: App) => {
        app.provide(toastKey, store)
      },
    },
  ]
}

afterEach(() => {
  vi.useRealTimers()
})

describe('toast store (createToastStore / useToast)', () => {
  it('pushes success, error and info toasts with unique ids', () => {
    const store = createToastStore()
    const id1 = store.success('Saved')
    store.error('Failed')
    store.info('Heads up')
    expect(store.toasts.value.map((toast) => toast.tone)).toEqual(['success', 'error', 'info'])
    expect(store.toasts.value.map((toast) => toast.message)).toEqual([
      'Saved',
      'Failed',
      'Heads up',
    ])
    expect(id1).toBe(store.toasts.value[0]?.id)
    store.dispose()
  })

  it('auto-dismisses toasts after the configured duration', () => {
    vi.useFakeTimers()
    const store = createToastStore({ duration: 1000 })
    store.success('Temporary')
    expect(store.toasts.value).toHaveLength(1)

    vi.advanceTimersByTime(999)
    expect(store.toasts.value).toHaveLength(1)
    vi.advanceTimersByTime(1)
    expect(store.toasts.value).toHaveLength(0)
  })

  it('keeps toasts until dismissed when duration is 0', () => {
    vi.useFakeTimers()
    const store = createToastStore({ duration: 0 })
    const id = store.success('Sticky')
    vi.advanceTimersByTime(60000)
    expect(store.toasts.value).toHaveLength(1)
    store.dismiss(id)
    expect(store.toasts.value).toHaveLength(0)
    store.dispose()
  })

  it('dismisses a single toast and cancels its timer', () => {
    vi.useFakeTimers()
    const store = createToastStore({ duration: 1000 })
    const id = store.success('First')
    store.info('Second')
    store.dismiss(id)
    expect(store.toasts.value.map((toast) => toast.message)).toEqual(['Second'])
    // Advancing past the first toast's TTL must not remove the second one early.
    vi.advanceTimersByTime(500)
    expect(store.toasts.value).toHaveLength(1)
    store.dispose()
  })

  it('caps the stack at max and drops the oldest toast', () => {
    const store = createToastStore({ max: 2, duration: 0 })
    store.success('One')
    store.success('Two')
    store.success('Three')
    expect(store.toasts.value.map((toast) => toast.message)).toEqual(['Two', 'Three'])
    store.dispose()
  })

  it('clear() empties the stack', () => {
    const store = createToastStore()
    store.success('A')
    store.error('B')
    store.clear()
    expect(store.toasts.value).toHaveLength(0)
  })

  it('useToast() falls back to the shared default store without a provider', () => {
    let seen: ToastStore | null = null
    const Harness = defineComponent({
      setup() {
        seen = useToast()
        return () => h('div')
      },
    })
    mount(Harness)
    expect(seen).toBe(defaultToastStore)
  })

  it('useToast() resolves the store provided through the app', () => {
    const store = createToastStore({ duration: 0 })
    let seen: ToastStore | null = null
    const Harness = defineComponent({
      setup() {
        seen = useToast()
        return () => h('div')
      },
    })
    mount(Harness, { global: { plugins: provideStore(store) } })
    expect(seen).toBe(store)
    store.dispose()
  })
})

describe('SToast component', () => {
  it('renders toasts with the right live-region roles', async () => {
    const store = createToastStore({ duration: 0 })
    const wrapper = mount(SToast, { global: { plugins: provideStore(store) } })

    store.success('Saved')
    store.error('Broken')
    store.info('FYI')
    await wrapper.vm.$nextTick()

    const toasts = wrapper.findAll('.s-toast')
    expect(toasts).toHaveLength(3)
    expect(toasts[0]?.attributes('role')).toBe('status')
    expect(toasts[1]?.attributes('role')).toBe('alert')
    expect(toasts[2]?.attributes('role')).toBe('status')
    expect(wrapper.find('.s-toast-viewport').attributes('aria-live')).toBe('polite')
    store.dispose()
  })

  it('dismisses a toast through its labelled close button', async () => {
    const store = createToastStore({ duration: 0 })
    const wrapper = mount(SToast, { global: { plugins: provideStore(store) } })
    store.success('Saved')
    await wrapper.vm.$nextTick()

    const close = wrapper.find('.s-toast__close')
    expect(close.attributes('aria-label')).toBe('Dismiss')
    await close.trigger('click')
    expect(store.toasts.value).toHaveLength(0)
    expect(wrapper.findAll('.s-toast')).toHaveLength(0)
    store.dispose()
  })

  it('renders nothing when the stack is empty', () => {
    const store = createToastStore()
    const wrapper = mount(SToast, { global: { plugins: provideStore(store) } })
    expect(wrapper.findAll('.s-toast')).toHaveLength(0)
    store.dispose()
  })
})
