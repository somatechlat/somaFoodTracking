import { describe, expect, it } from 'vitest'
import { defineComponent, type App, type Plugin } from 'vue'
import { flushPromises, mount } from '@vue/test-utils'
import SCombobox from '../src/components/SCombobox.vue'
import SDialog from '../src/components/SDialog.vue'
import SSelect from '../src/components/SSelect.vue'
import SSkeleton from '../src/components/SSkeleton.vue'
import STable from '../src/components/STable.vue'
import SToast from '../src/components/SToast.vue'
import { createToastStore, toastKey } from '../src/components/toast'
import {
  createSomaUiI18n,
  somaUiI18nKey,
  useSomaI18n,
  type SomaUiLocale,
} from '../src/i18n'

/** Provides a soma-ui i18n composer at the given locale, like the SomaUi plugin. */
function withLocale(locale: SomaUiLocale): Plugin[] {
  return [
    {
      install: (app: App) => {
        app.provide(somaUiI18nKey, createSomaUiI18n({ locale }))
      },
    },
  ]
}

describe('component strings use the provided i18n composer (Spanish)', () => {
  it('SCombobox renders the Spanish no-results state', async () => {
    const wrapper = mount(SCombobox, {
      props: { options: [] },
      global: { plugins: withLocale('es') },
    })
    await wrapper.find('input').trigger('keydown', { key: 'ArrowDown' })
    expect(wrapper.find('.s-combobox__status').text()).toBe('Sin resultados')
  })

  it('SCombobox renders the Spanish clear label', () => {
    const wrapper = mount(SCombobox, {
      props: { options: [{ value: 1, label: 'Uno' }], modelValue: 1, clearable: true },
      global: { plugins: withLocale('es') },
    })
    expect(wrapper.find('.s-combobox__clear').attributes('aria-label')).toBe('Limpiar')
  })

  it('SDialog renders the Spanish close label', () => {
    const wrapper = mount(SDialog, {
      props: { open: true, title: 'Borrar finca' },
      global: { plugins: withLocale('es') },
    })
    expect(wrapper.find('.s-dialog__close').attributes('aria-label')).toBe('Cerrar')
    wrapper.unmount()
  })

  it('SSelect renders the Spanish placeholder', () => {
    const wrapper = mount(SSelect, { global: { plugins: withLocale('es') } })
    expect(wrapper.findAll('option')[0]?.text()).toBe('Seleccionar…')
  })

  it('STable renders the Spanish empty state', () => {
    const wrapper = mount(STable, {
      props: { columns: [{ key: 'a', label: 'A' }], rows: [] },
      global: { plugins: withLocale('es') },
    })
    expect(wrapper.find('.s-table__empty').text()).toBe('No hay datos para mostrar')
  })

  it('SSkeleton announces the Spanish loading text', () => {
    const wrapper = mount(SSkeleton, {
      props: { announce: true },
      global: { plugins: withLocale('es') },
    })
    expect(wrapper.find('.sr-only').text()).toBe('Cargando…')
  })

  it('SToast renders the Spanish dismiss label', async () => {
    const store = createToastStore({ duration: 0 })
    const wrapper = mount(SToast, {
      global: {
        plugins: [
          ...withLocale('es'),
          {
            install: (app: App) => {
              app.provide(toastKey, store)
            },
          },
        ],
      },
    })
    store.success('Guardado')
    await wrapper.vm.$nextTick()
    expect(wrapper.find('.s-toast__close').attributes('aria-label')).toBe('Descartar')
    store.dispose()
  })
})

describe('component strings default to English without a provider', () => {
  it('SCombobox renders the English no-results state', async () => {
    const wrapper = mount(SCombobox, { props: { options: [] } })
    await wrapper.find('input').trigger('keydown', { key: 'ArrowDown' })
    expect(wrapper.find('.s-combobox__status').text()).toBe('No results')
  })

  it('STable renders the English empty state', () => {
    const wrapper = mount(STable, {
      props: { columns: [{ key: 'a', label: 'A' }], rows: [] },
    })
    expect(wrapper.find('.s-table__empty').text()).toBe('No data to display')
  })

  it('no component renders raw message keys', () => {
    const select = mount(SSelect)
    expect(select.findAll('option')[0]?.text()).not.toMatch(/^[a-z]+\.[a-zA-Z.]+$/)
  })
})

describe('useSomaI18n', () => {
  function mountProbe(plugins: Plugin[] = []) {
    const Probe = defineComponent({
      setup() {
        return { composer: useSomaI18n() }
      },
      render: () => null,
    })
    return mount(Probe, { global: { plugins } })
  }

  it('returns the provided composer', () => {
    const composer = createSomaUiI18n({ locale: 'es' })
    const wrapper = mountProbe([
      {
        install: (app: App) => {
          app.provide(somaUiI18nKey, composer)
        },
      },
    ])
    expect(wrapper.vm.composer).toBe(composer)
  })

  it('falls back to the built-in default composer', () => {
    const wrapper = mountProbe()
    expect(wrapper.vm.composer.locale.value).toBe('en')
  })

  it('switches locale on the provided composer', async () => {
    const composer = createSomaUiI18n({ locale: 'en' })
    const wrapper = mount(STable, {
      props: { columns: [{ key: 'a', label: 'A' }], rows: [] },
      global: {
        plugins: [
          {
            install: (app: App) => {
              app.provide(somaUiI18nKey, composer)
            },
          },
        ],
      },
    })
    expect(wrapper.find('.s-table__empty').text()).toBe('No data to display')
    composer.locale.value = 'es'
    await flushPromises()
    await wrapper.vm.$nextTick()
    expect(wrapper.find('.s-table__empty').text()).toBe('No hay datos para mostrar')
  })
})
