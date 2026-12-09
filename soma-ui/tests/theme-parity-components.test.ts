/**
 * Theme parity — component layer (SFT-38 §2.1/§2.2).
 *
 * Continuation of `theme-parity.test.ts` (split under the REQ-QUAL-04
 * 650-line cap). Layer 3 of the parity proof:
 *
 *  - every component stylesheet references only tokens that actually exist
 *    and hardcodes no colors;
 *  - every component renders identical structure + ARIA under
 *    `data-theme="dark"` and `data-theme="light"`;
 *  - the §2.2 signature interactions (card-brand hover, featured glow,
 *    section rule, CTA inversion) are wired to their hooks.
 */
import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import { defineComponent, h, type Component } from 'vue'
import SBadge from '../src/components/SBadge.vue'
import SButton from '../src/components/SButton.vue'
import SCard from '../src/components/SCard.vue'
import SCheckbox from '../src/components/SCheckbox.vue'
import SCombobox from '../src/components/SCombobox.vue'
import SDialog from '../src/components/SDialog.vue'
import SField from '../src/components/SField.vue'
import SFilterChips from '../src/components/SFilterChips.vue'
import SGauge from '../src/components/SGauge.vue'
import SHeatStrip from '../src/components/SHeatStrip.vue'
import SHistogram from '../src/components/SHistogram.vue'
import SIconTray from '../src/components/SIconTray.vue'
import SInput from '../src/components/SInput.vue'
import SMetricCard from '../src/components/SMetricCard.vue'
import SMiniBars from '../src/components/SMiniBars.vue'
import SSectionLabel from '../src/components/SSectionLabel.vue'
import SSegmentedControl from '../src/components/SSegmentedControl.vue'
import SSelect from '../src/components/SSelect.vue'
import SSkeleton from '../src/components/SSkeleton.vue'
import SSparkline from '../src/components/SSparkline.vue'
import SStatStrip from '../src/components/SStatStrip.vue'
import STable from '../src/components/STable.vue'
import STextarea from '../src/components/STextarea.vue'
import SThemeToggle from '../src/components/SThemeToggle.vue'
import STickScale from '../src/components/STickScale.vue'
import SToggle from '../src/components/SToggle.vue'
import SToast from '../src/components/SToast.vue'
import SWizardStepper from '../src/components/SWizardStepper.vue'
import { createToastStore, toastKey } from '../src/components/toast'
import type { STheme } from '../src/types'
import {
  THEMES,
  allStylesheets,
  componentFiles,
  componentStyle,
  componentSources,
  declaredTokens,
  installThemeHarness,
  referencedTokens,
  setTheme,
} from './theme-parity.helpers'

installThemeHarness()

/* ------------------------------------------------------- 3. components, both themes */

const COMPONENTS: Array<{ name: string; component: Component; props?: Record<string, unknown> }> = [
  { name: 'SBadge', component: SBadge, props: { tone: 'ok' } },
  { name: 'SButton', component: SButton, props: { variant: 'primary' } },
  { name: 'SCard', component: SCard, props: { title: 'Title', subtitle: 'Sub', label: 'Label' } },
  {
    name: 'SCheckbox',
    component: SCheckbox,
    props: { modelValue: true, label: 'Label', hint: 'Hint', indeterminate: true },
  },
  {
    name: 'SCombobox',
    component: SCombobox,
    props: {
      options: [
        { value: 'a', label: 'A' },
        { value: 'b', label: 'B' },
      ],
      modelValue: 'a',
    },
  },
  { name: 'SDialog', component: SDialog, props: { open: true, title: 'Title' } },
  { name: 'SField', component: SField, props: { label: 'Label', hint: 'Hint' } },
  {
    name: 'SFilterChips',
    component: SFilterChips,
    props: {
      chips: [
        { value: 'a', label: 'A', count: 2 },
        { value: 'b', label: 'B' },
      ],
      modelValue: ['a'],
    },
  },
  {
    name: 'SGauge',
    component: SGauge,
    props: { value: 72, max: 100 },
  },
  {
    name: 'SHeatStrip',
    component: SHeatStrip,
    props: { values: [1, 4, 2, 8, 3], columns: 5 },
  },
  {
    name: 'SHistogram',
    component: SHistogram,
    props: { values: [3, 6, 2, 9, 4], highlight: [3] },
  },
  {
    name: 'SIconTray',
    component: SIconTray,
    props: {
      items: [
        { value: 'grid', label: 'Grid' },
        { value: 'list', label: 'List' },
      ],
      modelValue: 'grid',
    },
  },
  { name: 'SInput', component: SInput, props: { modelValue: 'x' } },
  {
    name: 'SMetricCard',
    component: SMetricCard,
    props: {
      label: 'Yield',
      value: '128',
      unit: 'kg',
      chip: '+4%',
      chipTone: 'ok',
      stats: [{ label: 'Delta', value: '+4%', tone: 'ok' }],
    },
  },
  {
    name: 'SMiniBars',
    component: SMiniBars,
    props: {
      items: [
        { label: 'A', value: 3, tone: 'accent' },
        { label: 'B', value: 9, unit: 'kg' },
      ],
    },
  },
  { name: 'SSectionLabel', component: SSectionLabel, props: { label: 'Section' } },
  {
    name: 'SSegmentedControl',
    component: SSegmentedControl,
    props: {
      options: [
        { value: 'd', label: 'Day', tone: 'ok' },
        { value: 'w', label: 'Week' },
      ],
      modelValue: 'd',
    },
  },
  {
    name: 'SSelect',
    component: SSelect,
    props: {
      options: [
        { value: 1, label: 'One' },
        { value: 2, label: 'Two' },
      ],
      modelValue: 1,
    },
  },
  { name: 'SSkeleton', component: SSkeleton, props: { width: 80, height: 12 } },
  {
    name: 'SSparkline',
    component: SSparkline,
    props: { values: [2, 5, 3, 8, 6, 9] },
  },
  {
    name: 'SStatStrip',
    component: SStatStrip,
    props: {
      stats: [
        { label: 'Area', value: '12', unit: 'ha' },
        { label: 'Yield', value: '128', unit: 'kg', tone: 'ok' },
      ],
    },
  },
  {
    name: 'STable',
    component: STable,
    props: {
      columns: [
        { key: 'name', label: 'Name', sortable: true },
        { key: 'qty', label: 'Qty', type: 'number' },
        { key: 'state', label: 'State', type: 'chip', tones: { ok: 'ok' } },
        { key: 'flag', label: 'Flag', type: 'checkbox' },
      ],
      rows: [{ id: 1, name: 'Cherry', qty: 3, state: 'ok', flag: true }],
    },
  },
  { name: 'STextarea', component: STextarea, props: { modelValue: 'x' } },
  { name: 'SThemeToggle', component: SThemeToggle, props: { modelValue: 'dark' } },
  { name: 'SToggle', component: SToggle, props: { modelValue: true, label: 'Label', hint: 'Hint' } },
  {
    name: 'STickScale',
    component: STickScale,
    props: { value: 62, min: 0, max: 100, optimal: [30, 70] },
  },
  { name: 'SToast', component: SToast },
  {
    name: 'SWizardStepper',
    component: SWizardStepper,
    props: {
      steps: [
        { value: 'a', label: 'A' },
        { value: 'b', label: 'B' },
      ],
      current: 1,
    },
  },
]

/** Renders a component; the toast store is provided for every mount. */
function mountFor(component: Component, props: Record<string, unknown>) {
  return mount(component, {
    props,
    slots: { default: 'Body' },
    global: { provide: { [toastKey]: createToastStore() } },
  })
}

describe('theme parity — component token wiring', () => {
  it('references only tokens that exist', () => {
    const declared = declaredTokens(allStylesheets())
    for (const name of referencedTokens(componentSources())) {
      expect(declared.has(name), `${name} is referenced by a component but never declared`).toBe(
        true,
      )
    }
  })

  it('every component stylesheet uses the theme tokens (no hardcoded colors)', () => {
    for (const file of componentFiles()) {
      const style = componentStyle(file)
      // Design colors must come from tokens so both themes stay correct.
      const hardcoded = style.match(/#[0-9a-fA-F]{3,8}\b/g) ?? []
      expect(hardcoded, `${file} hardcodes colors`).toEqual([])
    }
  })
})

describe('theme parity — components render identically in dark and light', () => {
  for (const entry of COMPONENTS) {
    it(`${entry.name} renders the same structure and ARIA in both themes`, () => {
      const rendered: Record<STheme, string> = { dark: '', light: '' }
      for (const theme of THEMES) {
        setTheme(theme)
        const wrapper = mountFor(entry.component, entry.props ?? {})
        // `useId()` values differ per mount; normalize them before comparing.
        rendered[theme] = wrapper.html().replace(/\bv-\d+(?:-\d+)*\b/g, 'v-id')
        wrapper.unmount()
      }
      expect(rendered.dark, `${entry.name} differs between themes`).toBe(rendered.light)
      expect(rendered.dark.length).toBeGreaterThan(0)
    })
  }

  it('mounts every component with theme-aware styling hooks', () => {
    for (const entry of COMPONENTS) {
      setTheme('dark')
      const wrapper = mountFor(entry.component, entry.props ?? {})
      // Non-vacuous: each component renders a root carrying its style hook,
      // so the stylesheet can actually style it in either theme.
      expect(wrapper.classes().length, entry.name).toBeGreaterThan(0)
      expect(wrapper.html().length, entry.name).toBeGreaterThan(0)
      wrapper.unmount()
    }
  })
})

/* -------------------------------------------------- signature interactions (§2.2) */

describe('brand signature interactions (§2.2)', () => {
  const SCardProbe = defineComponent({
    render: () =>
      h(
        SCard,
        { title: 'T', brandHover: true, featured: true, href: '#detail' },
        { default: () => h('p', 'Body') },
      ),
  })

  it('wires the card-brand hover and featured classes', () => {
    const wrapper = mount(SCardProbe)
    const card = wrapper.find('.s-card')
    expect(card.classes()).toContain('s-card--brand-hover')
    expect(card.classes()).toContain('s-card--featured')
    // The affordance arrow is decorative: the card itself is the link.
    expect(wrapper.find('.s-card__arrow').attributes('aria-hidden')).toBe('true')
  })

  it('renders the section-label rule and label', () => {
    const wrapper = mount(SSectionLabel, { props: { label: 'Overview' } })
    expect(wrapper.find('.s-section-label__rule').exists()).toBe(true)
    expect(wrapper.find('.s-section-label').text()).toBe('Overview')
  })

  it('wires the CTA inversion tokens on the primary button', () => {
    const wrapper = mount(SButton, {
      props: { variant: 'primary' },
      slots: { default: 'Go' },
    })
    expect(wrapper.classes()).toContain('s-button--primary')
  })
})
