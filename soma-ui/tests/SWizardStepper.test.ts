import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import SWizardStepper from '../src/components/SWizardStepper.vue'
import { createSomaUiI18n, somaUiI18nKey } from '../src/i18n'
import type { SWizardStep } from '../src/types'

const STEPS: SWizardStep[] = [
  { value: 'company', label: 'Company' },
  { value: 'industry', label: 'Industry' },
  { value: 'modules', label: 'Modules' },
]

describe('SWizardStepper', () => {
  it('is a labelled navigation landmark listing the steps in order', () => {
    const wrapper = mount(SWizardStepper, { props: { steps: STEPS, current: 2 } })
    expect(wrapper.find('nav').attributes('aria-label')).toBe('Steps')
    expect(wrapper.findAll('li')).toHaveLength(3)
    expect(wrapper.findAll('.s-wizard-stepper__title').map((n) => n.text())).toEqual([
      'Company',
      'Industry',
      'Modules',
    ])
  })

  it('numbers the steps with zero-padded mono figures', () => {
    const wrapper = mount(SWizardStepper, { props: { steps: STEPS, current: 1 } })
    expect(wrapper.findAll('.s-wizard-stepper__number').map((n) => n.text())).toEqual([
      '01',
      '02',
      '03',
    ])
  })

  it('marks the current step with aria-current and the brand pill', () => {
    const wrapper = mount(SWizardStepper, { props: { steps: STEPS, current: 2 } })
    const buttons = wrapper.findAll('button')
    expect(buttons[0]?.attributes('aria-current')).toBeUndefined()
    expect(buttons[1]?.attributes('aria-current')).toBe('step')
    expect(buttons[1]?.classes()).toContain('is-current')
    expect(buttons[2]?.attributes('aria-current')).toBeUndefined()
    expect(buttons[1]?.text()).toContain('Current step')
  })

  it('shows the check glyph and Completed status on finished steps', () => {
    const wrapper = mount(SWizardStepper, { props: { steps: STEPS, current: 3 } })
    const first = wrapper.findAll('button')[0]
    expect(first?.classes()).toContain('is-complete')
    expect(first?.find('svg.s-wizard-stepper__check').exists()).toBe(true)
    expect(first?.text()).toContain('Completed')
  })

  it('emits the 1-based step number when a reached step is chosen', async () => {
    const wrapper = mount(SWizardStepper, { props: { steps: STEPS, current: 3 } })
    await wrapper.findAll('button')[0]?.trigger('click')
    expect(wrapper.emitted('select')).toEqual([[1]])

    await wrapper.findAll('button')[2]?.trigger('click')
    expect(wrapper.emitted('select')).toEqual([[1], [3]])
  })

  it('locks steps ahead until reached by default', async () => {
    const wrapper = mount(SWizardStepper, { props: { steps: STEPS, current: 1 } })
    const ahead = wrapper.findAll('button')[2]
    expect(ahead?.attributes('disabled')).toBeDefined()
    expect(ahead?.text()).toContain('Pending')
    await ahead?.trigger('click')
    expect(wrapper.emitted('select')).toBeUndefined()
  })

  it('lets an explicit disabled flag override the default policy', async () => {
    const steps: SWizardStep[] = [
      { value: 'a', label: 'A' },
      { value: 'b', label: 'B', disabled: false },
      { value: 'c', label: 'C', disabled: true },
    ]
    const wrapper = mount(SWizardStepper, { props: { steps, current: 1 } })
    const buttons = wrapper.findAll('button')
    expect(buttons[1]?.attributes('disabled')).toBeUndefined()
    expect(buttons[2]?.attributes('disabled')).toBeDefined()

    await buttons[1]?.trigger('click')
    expect(wrapper.emitted('select')).toEqual([[2]])
    await buttons[2]?.trigger('click')
    expect(wrapper.emitted('select')).toEqual([[2]])
  })

  it('honours an explicit nav label and translates the default one', () => {
    const explicit = mount(SWizardStepper, {
      props: { steps: STEPS, current: 1, label: 'Provisioning' },
    })
    expect(explicit.find('nav').attributes('aria-label')).toBe('Provisioning')

    const spanish = mount(SWizardStepper, {
      props: { steps: STEPS, current: 2 },
      global: { provide: { [somaUiI18nKey]: createSomaUiI18n({ locale: 'es' }) } },
    })
    expect(spanish.find('nav').attributes('aria-label')).toBe('Pasos')
    expect(spanish.findAll('button')[0]?.text()).toContain('Completado')
    expect(spanish.findAll('button')[1]?.text()).toContain('Paso actual')
    expect(spanish.findAll('button')[2]?.text()).toContain('Pendiente')
  })
})
