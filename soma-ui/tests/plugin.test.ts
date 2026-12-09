import { describe, expect, it } from 'vitest'
import { createApp, defineComponent, h, type App } from 'vue'
import { mount } from '@vue/test-utils'
import { createI18n } from 'vue-i18n'
import SSelect from '../src/components/SSelect.vue'
import { defaultToastStore, useToast, type ToastStore } from '../src/components/toast'
import {
  createSomaUiI18n,
  somaUiMessages,
  useSomaI18n,
  withSomaUiMessages,
} from '../src/i18n'
import { SomaUi, type SomaUiOptions } from '../src/plugin'

function probeApp(options?: SomaUiOptions): { text: string; toast: ToastStore | null } {
  let toast: ToastStore | null = null
  const Probe = defineComponent({
    setup() {
      const i18n = useSomaI18n()
      toast = useToast()
      return () => h('span', `locale=${i18n.locale.value}`)
    },
  })
  const wrapper = mount(Probe, {
    global: { plugins: [[SomaUi, options ?? {}]] },
  })
  return { text: wrapper.text(), toast }
}

describe('SomaUi plugin', () => {
  it('registers every S* component globally', () => {
    const app = createApp({ render: () => null })
    app.use(SomaUi)
    const names = [
      'SBadge',
      'SButton',
      'SCard',
      'SCombobox',
      'SDialog',
      'SField',
      'SInput',
      'SSelect',
      'SSkeleton',
      'STable',
      'STextarea',
      'SToast',
    ]
    for (const name of names) {
      expect(app.component(name), `missing global component: ${name}`).toBeTruthy()
    }
  })

  it('provides its own i18n composer and toast store', () => {
    const { text, toast } = probeApp()
    expect(text).toBe('locale=en')
    expect(toast).not.toBeNull()
    expect(toast).not.toBe(defaultToastStore)
  })

  it('honours the locale option for the built-in composer', () => {
    const { text } = probeApp({ locale: 'es' })
    expect(text).toBe('locale=es')
  })

  it('uses a host composer passed as options.i18n', () => {
    const composer = createSomaUiI18n({ locale: 'es' })
    const { text } = probeApp({ i18n: composer })
    expect(text).toBe('locale=es')
  })

  it('uses the global composer of a full vue-i18n instance', () => {
    const i18n = createI18n({
      legacy: false,
      locale: 'es',
      fallbackLocale: 'en',
      missingWarn: false,
      fallbackWarn: false,
      messages: withSomaUiMessages({ en: {}, es: {} }),
    })
    const { text } = probeApp({ i18n: i18n as unknown as SomaUiOptions['i18n'] })
    expect(text).toBe('locale=es')
  })

  it('renders component strings from the host instance passed via options.i18n', () => {
    const composer = createSomaUiI18n({ locale: 'es' })
    const wrapper = mount(SSelect, {
      global: { plugins: [[SomaUi, { i18n: composer }]] },
    })
    expect(wrapper.findAll('option')[0]?.text()).toBe('Seleccionar…')
  })
})

describe('withSomaUiMessages', () => {
  it('merges component strings into host catalogs without dropping host keys', () => {
    const merged = withSomaUiMessages({
      en: { appTitle: 'Soma' },
      es: { appTitle: 'Soma' },
    })
    expect(merged.en['appTitle']).toBe('Soma')
    expect(merged.en['clear']).toBe(somaUiMessages.en['clear'])
    expect(merged.es['clear']).toBe(somaUiMessages.es['clear'])
  })

  it('gives host keys precedence over component strings with the same name', () => {
    const merged = withSomaUiMessages({ en: { clear: 'Custom clear' }, es: {} })
    expect(merged.en['clear']).toBe('Custom clear')
    expect(merged.es['clear']).toBe(somaUiMessages.es['clear'])
  })
})
