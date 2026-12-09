import { describe, expect, it } from 'vitest'
import { defineComponent, h, nextTick, ref } from 'vue'
import { flushPromises, mount } from '@vue/test-utils'
import SDialog from '../src/components/SDialog.vue'

function mountHarness() {
  const Harness = defineComponent({
    setup() {
      const open = ref(false)
      return () =>
        h('div', [
          h('button', { id: 'trigger', onClick: () => (open.value = true) }, 'Open'),
          h(
            SDialog,
            {
              open: open.value,
              title: 'Delete farm',
              description: 'This cannot be undone.',
              'onUpdate:open': (value: boolean) => (open.value = value),
            },
            {
              default: () => [
                h('button', { id: 'first' }, 'First'),
                h('button', { id: 'second' }, 'Second'),
              ],
              actions: () => h('button', { id: 'action' }, 'Confirm'),
            },
          ),
        ])
    },
  })
  return mount(Harness, { attachTo: document.body })
}

describe('SDialog — rendering', () => {
  it('renders nothing while closed', () => {
    const wrapper = mountHarness()
    expect(wrapper.find('[role="dialog"]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('wires aria-labelledby and aria-describedby to title and description', async () => {
    const wrapper = mountHarness()
    await wrapper.find('#trigger').trigger('click')
    await flushPromises()

    const panel = wrapper.find('[role="dialog"]')
    expect(panel.attributes('aria-modal')).toBe('true')
    const titleId = panel.attributes('aria-labelledby')
    const descriptionId = panel.attributes('aria-describedby')
    expect(titleId).toBeTruthy()
    expect(descriptionId).toBeTruthy()
    expect(document.getElementById(titleId ?? '')?.textContent).toBe('Delete farm')
    expect(document.getElementById(descriptionId ?? '')?.textContent).toBe(
      'This cannot be undone.',
    )
    wrapper.unmount()
  })

  it('renders body and actions slots', async () => {
    const wrapper = mountHarness()
    await wrapper.find('#trigger').trigger('click')
    await flushPromises()
    expect(wrapper.find('#first').exists()).toBe(true)
    expect(wrapper.find('#action').exists()).toBe(true)
    wrapper.unmount()
  })
})

describe('SDialog — closing behaviour', () => {
  it('emits update:open=false when the close button is used', async () => {
    const wrapper = mount(SDialog, {
      props: { open: true, title: 'T' },
      attachTo: document.body,
    })
    const close = wrapper.find('.s-dialog__close')
    expect(close.attributes('aria-label')).toBe('Close')
    await close.trigger('click')
    expect(wrapper.emitted('update:open')).toEqual([[false]])
    wrapper.unmount()
  })

  it('emits update:open=false on Escape and on backdrop mousedown', async () => {
    const wrapper = mount(SDialog, {
      props: { open: true, title: 'T' },
      attachTo: document.body,
    })
    await wrapper.find('[role="dialog"]').trigger('keydown', { key: 'Escape' })
    expect(wrapper.emitted('update:open')).toEqual([[false]])

    await wrapper.find('.s-dialog').trigger('mousedown')
    expect(wrapper.emitted('update:open')).toEqual([[false], [false]])
    wrapper.unmount()
  })

  it('ignores Escape and backdrop clicks when dismissible is false', async () => {
    const wrapper = mount(SDialog, {
      props: { open: true, title: 'T', dismissible: false },
      attachTo: document.body,
    })
    await wrapper.find('[role="dialog"]').trigger('keydown', { key: 'Escape' })
    await wrapper.find('.s-dialog').trigger('mousedown')
    expect(wrapper.emitted('update:open')).toBeUndefined()
    wrapper.unmount()
  })

  it('still closes through the close button when dismissible is false', async () => {
    const wrapper = mount(SDialog, {
      props: { open: true, title: 'T', dismissible: false },
      attachTo: document.body,
    })
    await wrapper.find('.s-dialog__close').trigger('click')
    expect(wrapper.emitted('update:open')).toEqual([[false]])
    wrapper.unmount()
  })

  it('hides the close button when closeable is false', () => {
    const wrapper = mount(SDialog, {
      props: { open: true, title: 'T', closeable: false },
      attachTo: document.body,
    })
    expect(wrapper.find('.s-dialog__close').exists()).toBe(false)
    wrapper.unmount()
  })
})

describe('SDialog — focus management', () => {
  it('moves focus into the dialog on open and restores it on close', async () => {
    const wrapper = mountHarness()
    const trigger = wrapper.find('#trigger')
    ;(trigger.element as HTMLElement).focus()
    await trigger.trigger('click')
    await flushPromises()

    const panel = wrapper.find('[role="dialog"]')
    expect(document.activeElement).toBe(panel.element)

    await wrapper.find('.s-dialog__close').trigger('click')
    await flushPromises()
    expect(document.activeElement).toBe(trigger.element)
    wrapper.unmount()
  })

  it('traps Tab and Shift+Tab inside the dialog', async () => {
    const wrapper = mountHarness()
    await wrapper.find('#trigger').trigger('click')
    await flushPromises()

    const closeButton = wrapper.find('.s-dialog__close')
    const lastButton = wrapper.find('#action')
    expect(closeButton.classes()).toContain('s-dialog__close')
    expect(lastButton.attributes('id')).toBe('action')

    ;(lastButton.element as HTMLElement).focus()
    await lastButton.trigger('keydown', { key: 'Tab' })
    expect(document.activeElement).toBe(closeButton.element)

    await closeButton.trigger('keydown', { key: 'Tab', shiftKey: true })
    expect(document.activeElement).toBe(lastButton.element)
    wrapper.unmount()
  })
})

describe('SDialog — scroll lock', () => {
  it('locks body scroll while open and restores it when closed', async () => {
    const wrapper = mountHarness()
    await wrapper.find('#trigger').trigger('click')
    await flushPromises()
    expect(document.body.style.overflow).toBe('hidden')

    await wrapper.find('.s-dialog__close').trigger('click')
    await flushPromises()
    expect(document.body.style.overflow).toBe('')
    wrapper.unmount()
  })

  it('restores scroll when unmounted while open', async () => {
    const wrapper = mount(SDialog, {
      props: { open: true, title: 'T' },
      attachTo: document.body,
    })
    await nextTick()
    expect(document.body.style.overflow).toBe('hidden')
    wrapper.unmount()
    expect(document.body.style.overflow).toBe('')
  })
})
