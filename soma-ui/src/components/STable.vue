<script setup lang="ts">
import { computed, ref } from 'vue'
import { useSomaI18n } from '../i18n'
import SBadge from './SBadge.vue'
import SSkeleton from './SSkeleton.vue'
import type { STableAlign, STableColumn, STableRow, STableSortDir, STone } from '../types'

interface STableProps {
  columns: STableColumn[]
  rows?: STableRow[]
  loading?: boolean
  /** Number of skeleton rows while loading. */
  loadingRows?: number
  /** Controlled sort column key; omit for built-in client-side sorting. */
  sortBy?: string
  /** Controlled sort direction (with `sortBy`). */
  sortDir?: STableSortDir
  /** Accessible caption (visually hidden). */
  caption?: string
  /** Override the empty-state message. */
  emptyText?: string
  /** Row object property used as the Vue key (falls back to the row index). */
  rowKey?: string
}

const props = withDefaults(defineProps<STableProps>(), {
  rows: () => [],
  loading: false,
  loadingRows: 5,
  sortBy: undefined,
  sortDir: 'asc',
  caption: undefined,
  emptyText: undefined,
  rowKey: 'id',
})

const emit = defineEmits<{
  'update:sortBy': [key: string]
  'update:sortDir': [dir: STableSortDir]
}>()

const { t } = useSomaI18n()

const internalSort = ref<{ key: string; dir: STableSortDir } | null>(null)

/** Sort in effect: controlled via props when `sortBy` is set, else internal. */
const effectiveSort = computed<{ key: string; dir: STableSortDir } | null>(() => {
  if (props.sortBy !== undefined) return { key: props.sortBy, dir: props.sortDir }
  return internalSort.value
})

function toggleSort(column: STableColumn): void {
  if (!column.sortable) return
  const current = effectiveSort.value
  const next: { key: string; dir: STableSortDir } =
    current && current.key === column.key
      ? { key: column.key, dir: current.dir === 'asc' ? 'desc' : 'asc' }
      : { key: column.key, dir: 'asc' }
  internalSort.value = next
  emit('update:sortBy', next.key)
  emit('update:sortDir', next.dir)
}

function compareValues(a: unknown, b: unknown): number {
  if (a === b) return 0
  if (a === null || a === undefined) return -1
  if (b === null || b === undefined) return 1
  if (typeof a === 'number' && typeof b === 'number') return a - b
  return String(a).localeCompare(String(b))
}

/** Stable client-side sort so clicking headers reorders plain row arrays. */
const sortedRows = computed<STableRow[]>(() => {
  const sort = effectiveSort.value
  if (!sort) return props.rows
  const column = props.columns.find((col) => col.key === sort.key)
  if (!column || !column.sortable) return props.rows
  const decorated = props.rows.map((row, index) => ({ row, index }))
  decorated.sort((a, b) => {
    const cmp = compareValues(a.row[sort.key], b.row[sort.key])
    return cmp !== 0 ? (sort.dir === 'asc' ? cmp : -cmp) : a.index - b.index
  })
  return decorated.map((entry) => entry.row)
})

function ariaSort(column: STableColumn): 'ascending' | 'descending' | 'none' | undefined {
  if (!column.sortable) return undefined
  const sort = effectiveSort.value
  if (!sort || sort.key !== column.key) return 'none'
  return sort.dir === 'asc' ? 'ascending' : 'descending'
}

function sortGlyph(column: STableColumn): string {
  const sort = effectiveSort.value
  if (!sort || sort.key !== column.key) return '↕'
  return sort.dir === 'asc' ? '↑' : '↓'
}

function alignClass(align: STableAlign | undefined): string | undefined {
  return align ? `s-table__cell--${align}` : undefined
}

/** Numbers are right-aligned by default (§2.1 table numerals recipe). */
function effectiveAlign(column: STableColumn): STableAlign | undefined {
  return column.align ?? (column.type === 'number' ? 'right' : undefined)
}

function typeClass(column: STableColumn): string {
  return `s-table__cell--${column.type ?? 'text'}`
}

function chipTone(column: STableColumn, value: unknown): STone {
  return column.tones?.[String(value)] ?? 'neutral'
}

function isChecked(value: unknown): boolean {
  return Boolean(value)
}

function displayValue(value: unknown): string {
  return value === null || value === undefined ? '' : String(value)
}

function rowKeyOf(row: STableRow, index: number): string | number {
  const key = row[props.rowKey]
  return typeof key === 'string' || typeof key === 'number' ? key : index
}

const SKELETON_WIDTHS = ['60%', '80%', '45%', '70%', '55%'] as const

function skeletonWidth(index: number): string {
  return SKELETON_WIDTHS[index % SKELETON_WIDTHS.length] ?? '60%'
}
</script>

<template>
  <div class="s-table">
    <table class="s-table__table">
      <caption v-if="props.caption" class="sr-only">{{ props.caption }}</caption>
      <thead>
        <tr>
          <th
            v-for="column in props.columns"
            :key="column.key"
            scope="col"
            class="s-table__th"
            :class="[alignClass(effectiveAlign(column)), typeClass(column)]"
            :aria-sort="ariaSort(column)"
          >
            <button
              v-if="column.sortable"
              type="button"
              class="s-table__sort"
              @click="toggleSort(column)"
            >
              {{ column.label }}
              <span class="s-table__sort-glyph" aria-hidden="true">{{ sortGlyph(column) }}</span>
            </button>
            <template v-else>{{ column.label }}</template>
          </th>
        </tr>
      </thead>
      <tbody>
        <template v-if="props.loading">
          <tr
            v-for="n in props.loadingRows"
            :key="`skeleton-${n}`"
            class="s-table__row s-table__row--skeleton"
            aria-hidden="true"
          >
            <td
              v-for="(column, columnIndex) in props.columns"
              :key="column.key"
              class="s-table__td"
              :class="alignClass(column.align)"
            >
              <SSkeleton :width="skeletonWidth(columnIndex)" height="12px" />
            </td>
          </tr>
        </template>
        <tr v-else-if="sortedRows.length === 0" class="s-table__row s-table__row--empty">
          <td :colspan="props.columns.length" class="s-table__td s-table__empty">
            <slot name="empty">{{ props.emptyText ?? t('tableEmpty') }}</slot>
          </td>
        </tr>
        <template v-else>
          <tr
            v-for="(row, rowIndex) in sortedRows"
            :key="rowKeyOf(row, rowIndex)"
            class="s-table__row"
          >
            <td
              v-for="column in props.columns"
              :key="column.key"
              class="s-table__td"
              :class="[alignClass(effectiveAlign(column)), typeClass(column)]"
            >
              <slot
                :name="`cell-${String(column.key)}`"
                :row="row"
                :value="row[column.key]"
                :column="column"
              >
                <input
                  v-if="column.type === 'checkbox'"
                  class="s-table__checkbox"
                  type="checkbox"
                  :checked="isChecked(row[column.key])"
                  disabled
                />
                <SBadge
                  v-else-if="column.type === 'chip'"
                  :tone="chipTone(column, row[column.key])"
                >
                  {{ displayValue(row[column.key]) }}
                </SBadge>
                <span v-else-if="column.type === 'number'" class="s-table__number">
                  {{ displayValue(row[column.key]) }}
                </span>
                <template v-else>{{ displayValue(row[column.key]) }}</template>
              </slot>
            </td>
          </tr>
        </template>
      </tbody>
    </table>
    <p v-if="props.loading" class="sr-only" role="status">{{ t('loading') }}</p>
  </div>
</template>

<style scoped>
.s-table {
  width: 100%;
  overflow-x: auto;
  font-family: var(--sft-font-sans);
  background: var(--sft-card);
  border: 1px solid var(--sft-card-border);
  border-radius: var(--sft-radius-card-sm);
}

.s-table__table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
  font-size: var(--sft-font-size-sm);
  color: var(--sft-text);
}

.s-table__th {
  padding: var(--sft-space-3);
  /* Rounded separators (§2.1): each row is separated by a hairline rule. */
  border-bottom: 1px solid var(--sft-border-strong);
  color: var(--sft-text-muted);
  font-family: var(--sft-font-mono);
  font-size: var(--sft-font-size-micro-sm);
  font-weight: var(--sft-weight-medium);
  letter-spacing: var(--sft-tracking-micro);
  text-transform: uppercase;
  text-align: left;
  white-space: nowrap;
}

.s-table__td {
  padding: var(--sft-space-3);
  border-bottom: 1px solid var(--sft-border);
  text-align: left;
  vertical-align: middle;
  transition: background-color var(--sft-duration-fast) var(--sft-ease);
}

/* Hover tint (§2.1). */
.s-table__row:hover .s-table__td {
  background: var(--sft-hover-tint);
}

.s-table__row--empty:hover .s-table__td {
  background: transparent;
}

.s-table__number {
  font-variant-numeric: tabular-nums;
  font-feature-settings: 'tnum';
}

.s-table__checkbox {
  width: 16px;
  height: 16px;
  accent-color: var(--sft-accent);
  cursor: default;
}

.s-table__cell--center {
  text-align: center;
}

.s-table__cell--right {
  text-align: right;
}

.s-table__cell--number,
.s-table__cell--number .s-table__number {
  font-variant-numeric: tabular-nums;
  font-feature-settings: 'tnum';
}

.s-table__sort {
  display: inline-flex;
  align-items: center;
  gap: var(--sft-space-1);
  padding: 0;
  background: none;
  border: none;
  color: inherit;
  font: inherit;
  text-transform: inherit;
  letter-spacing: inherit;
  cursor: pointer;
}

.s-table__sort:hover {
  color: var(--sft-text);
}

.s-table__sort:focus-visible {
  outline: var(--sft-focus-ring-width) solid var(--sft-focus-ring-color);
  outline-offset: var(--sft-focus-ring-offset);
}

.s-table__sort-glyph {
  font-size: var(--sft-font-size-xs);
}

.s-table__empty {
  padding: var(--sft-space-8) var(--sft-space-3);
  color: var(--sft-text-muted);
  text-align: center;
}

.s-table__row--empty .s-table__td,
.s-table__row:last-child .s-table__td {
  border-bottom: none;
}

.s-table__row--skeleton .s-table__td {
  border-bottom-color: transparent;
}

@media (prefers-reduced-motion: reduce) {
  .s-table__td {
    transition-duration: 1ms;
  }
}
</style>
