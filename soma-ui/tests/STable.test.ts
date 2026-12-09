import { describe, expect, it } from 'vitest'
import { h } from 'vue'
import { mount, type VueWrapper } from '@vue/test-utils'
import STable from '../src/components/STable.vue'
import type { STableColumn, STableRow } from '../src/types'

const COLUMNS: STableColumn[] = [
  { key: 'name', label: 'Name', sortable: true },
  { key: 'qty', label: 'Qty', align: 'right' },
]

const ROWS: STableRow[] = [
  { id: 1, name: 'Cherry', qty: 3 },
  { id: 2, name: 'Apple', qty: 1 },
  { id: 3, name: 'Banana', qty: 2 },
]

function rowNames(wrapper: VueWrapper): string[] {
  return wrapper.findAll('tbody tr').map((tr) => tr.find('td').text())
}

describe('STable — rendering', () => {
  it('renders column headers and row values', () => {
    const wrapper = mount(STable, { props: { columns: COLUMNS, rows: ROWS } })
    const headers = wrapper.findAll('th')
    expect(headers[0]?.text()).toContain('Name')
    expect(headers[1]?.text()).toBe('Qty')
    expect(rowNames(wrapper)).toEqual(['Cherry', 'Apple', 'Banana'])
  })

  it('renders empty strings for nullish cell values', () => {
    const wrapper = mount(STable, {
      props: { columns: COLUMNS, rows: [{ id: 1, name: null, qty: undefined }] },
    })
    expect(wrapper.find('tbody td').text()).toBe('')
  })

  it('applies alignment classes and renders the sr-only caption', () => {
    const wrapper = mount(STable, {
      props: { columns: COLUMNS, rows: ROWS, caption: 'Inventory snapshot' },
    })
    const caption = wrapper.find('caption')
    expect(caption.text()).toBe('Inventory snapshot')
    expect(caption.classes()).toContain('sr-only')

    const rightCells = wrapper.findAll('.s-table__cell--right')
    // one th + one td per row
    expect(rightCells).toHaveLength(4)
  })

  it('renders per-column cell slots with row and value scope', () => {
    const wrapper = mount(STable, {
      props: { columns: COLUMNS, rows: [{ id: 1, name: 'Apple', qty: 5 }] },
      slots: {
        'cell-qty': (scope: { value: unknown }) =>
          h('span', { class: 'qty' }, `qty=${String(scope.value)}`),
      },
    })
    expect(wrapper.find('.qty').text()).toBe('qty=5')
  })
})

describe('STable — sorting', () => {
  it('sorts rows client-side on header click and emits the sort state', async () => {
    const wrapper = mount(STable, { props: { columns: COLUMNS, rows: ROWS } })
    const sortButton = wrapper.find('th .s-table__sort')
    await sortButton.trigger('click')

    expect(wrapper.emitted('update:sortBy')).toEqual([['name']])
    expect(wrapper.emitted('update:sortDir')).toEqual([['asc']])
    expect(rowNames(wrapper)).toEqual(['Apple', 'Banana', 'Cherry'])
    expect(wrapper.find('th').attributes('aria-sort')).toBe('ascending')

    await wrapper.find('th .s-table__sort').trigger('click')
    expect(wrapper.emitted('update:sortDir')).toEqual([['asc'], ['desc']])
    expect(rowNames(wrapper)).toEqual(['Cherry', 'Banana', 'Apple'])
    expect(wrapper.find('th').attributes('aria-sort')).toBe('descending')
  })

  it('marks unsorted sortable columns with aria-sort=none and leaves others bare', () => {
    const wrapper = mount(STable, { props: { columns: COLUMNS, rows: ROWS } })
    const headers = wrapper.findAll('th')
    expect(headers[0]?.attributes('aria-sort')).toBe('none')
    expect(headers[1]?.attributes('aria-sort')).toBeUndefined()
    expect(headers[1]?.find('button').exists()).toBe(false)
    expect(headers[1]?.text()).toBe('Qty')
  })

  it('respects controlled sortBy/sortDir props', () => {
    const wrapper = mount(STable, {
      props: { columns: COLUMNS, rows: ROWS, sortBy: 'name', sortDir: 'desc' },
    })
    expect(rowNames(wrapper)).toEqual(['Cherry', 'Banana', 'Apple'])
    expect(wrapper.find('th').attributes('aria-sort')).toBe('descending')
  })

  it('sorts numbers numerically', async () => {
    const columns: STableColumn[] = [{ key: 'qty', label: 'Qty', sortable: true }]
    const numeric = mount(STable, {
      props: { columns, rows: [{ id: 1, qty: 10 }, { id: 2, qty: 2 }, { id: 3, qty: 3 }] },
    })
    await numeric.find('th .s-table__sort').trigger('click')
    const cells = numeric.findAll('tbody td').map((td) => td.text())
    expect(cells).toEqual(['2', '3', '10'])
  })
})

describe('STable — loading and empty states', () => {
  it('renders skeleton rows and announces loading while loading', () => {
    const wrapper = mount(STable, {
      props: { columns: COLUMNS, rows: ROWS, loading: true, loadingRows: 3 },
    })
    const skeletonRows = wrapper.findAll('tbody tr')
    expect(skeletonRows).toHaveLength(3)
    for (const row of skeletonRows) {
      expect(row.attributes('aria-hidden')).toBe('true')
    }
    const status = wrapper.find('[role="status"]')
    expect(status.text()).toBe('Loading…')
  })

  it('shows the honest empty state when there are no rows', () => {
    const wrapper = mount(STable, { props: { columns: COLUMNS, rows: [] } })
    const empty = wrapper.find('.s-table__empty')
    expect(empty.text()).toBe('No data to display')
    expect(empty.attributes('colspan')).toBe('2')
    expect(wrapper.find('[role="status"]').exists()).toBe(false)
  })

  it('supports custom empty text and an empty slot', () => {
    const text = mount(STable, {
      props: { columns: COLUMNS, rows: [], emptyText: 'Nothing harvested yet' },
    })
    expect(text.find('.s-table__empty').text()).toBe('Nothing harvested yet')

    const slotted = mount(STable, {
      props: { columns: COLUMNS, rows: [] },
      slots: { empty: '<button>Add first row</button>' },
    })
    expect(slotted.find('.s-table__empty button').text()).toBe('Add first row')
  })
})
