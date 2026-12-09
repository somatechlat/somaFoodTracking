<script setup lang="ts">
import { computed } from 'vue'
import { useSomaI18n } from '../i18n'
import type { SIconTrayItem } from '../types'

interface SIconTrayProps {
  items: SIconTrayItem[]
  /** Value of the currently selected item (controlled). */
  modelValue?: string
  /** Toolbar label; defaults to the translated `iconTrayLabel` string. */
  label?: string
  disabled?: boolean
}

const props = withDefaults(defineProps<SIconTrayProps>(), {
  modelValue: undefined,
  label: undefined,
  disabled: false,
})

const emit = defineEmits<{
  select: [value: string]
}>()

const { t } = useSomaI18n()

/** Toolbar label always resolves through a translation catalog. */
const toolbarAttrs = computed<Record<string, unknown>>(() => ({
  'aria-label': props.label ?? t('iconTrayLabel'),
}))

function isSelected(item: SIconTrayItem): boolean {
  return item.value === props.modelValue
}

function activate(item: SIconTrayItem): void {
  if (props.disabled || item.disabled) return
  emit('select', item.value)
}

function onKeydown(event: KeyboardEvent): void {
  const forward = event.key === 'ArrowRight'
  const backward = event.key === 'ArrowLeft'
  if (!forward && !backward) return
  event.preventDefault()
  const buttons = Array.from(
    (event.currentTarget as HTMLElement).querySelectorAll<HTMLButtonElement>('button:not(:disabled)'),
  )
  const current = buttons.indexOf(document.activeElement as HTMLButtonElement)
  const step = forward ? 1 : buttons.length - 1
  const next = buttons[(current + step) % buttons.length]
  next?.focus()
}
</script>

<template>
  <div
    class="s-icon-tray"
    role="toolbar"
    v-bind="toolbarAttrs"
    :class="{ 'is-disabled': props.disabled }"
    @keydown="onKeydown"
  >
    <template v-for="(item, index) in props.items" :key="item.value">
      <span v-if="index > 0" class="s-icon-tray__divider" aria-hidden="true"></span>
      <button
        type="button"
        class="s-icon-tray__item s-focus-ring"
        :class="{ 'is-active': isSelected(item) }"
        :disabled="props.disabled || item.disabled"
        :aria-pressed="props.modelValue === undefined ? undefined : isSelected(item) ? 'true' : 'false'"
        @click="activate(item)"
      >
        <span class="s-icon-tray__icon" aria-hidden="true">
          <slot name="icon" :item="item" :active="isSelected(item)">
            <svg viewBox="0 0 16 16" focusable="false">
              <circle cx="8" cy="8" r="2.5" fill="currentColor" />
            </svg>
          </slot>
        </span>
        <span class="s-icon-tray__label">{{ item.label }}</span>
        <span v-if="item.hint" class="s-icon-tray__hint">{{ item.hint }}</span>
      </button>
    </template>
  </div>
</template>

<style scoped>
.s-icon-tray {
  display: inline-flex;
  align-items: center;
  gap: var(--sft-space-1);
  padding: var(--sft-space-1);
  background: var(--sft-chrome);
  border: 1px solid var(--sft-chrome-border);
  border-radius: var(--sft-radius-pill);
}

.s-icon-tray__divider {
  width: 1px;
  height: 20px;
  flex: none;
  background: var(--sft-border-strong);
}

.s-icon-tray__item {
  display: inline-flex;
  align-items: center;
  gap: var(--sft-space-2);
  padding: var(--sft-space-2) var(--sft-space-3);
  background: transparent;
  border: none;
  border-radius: var(--sft-radius-pill);
  color: var(--sft-text-muted);
  font-family: var(--sft-font-mono);
  font-size: var(--sft-font-size-micro-sm);
  font-weight: var(--sft-weight-medium);
  letter-spacing: var(--sft-tracking-micro);
  text-transform: uppercase;
  white-space: nowrap;
  cursor: pointer;
  transition:
    background-color var(--sft-duration-base) var(--sft-ease),
    color var(--sft-duration-base) var(--sft-ease);
}

.s-icon-tray__item:hover:not(:disabled) {
  background: var(--sft-hover-tint);
  color: var(--sft-text);
}

.s-icon-tray__item.is-active {
  background: var(--sft-accent-surface);
  color: var(--sft-accent-text);
}

.s-icon-tray__item:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.s-icon-tray__icon {
  display: inline-flex;
  align-items: center;
}

.s-icon-tray__icon svg {
  width: 14px;
  height: 14px;
}

.s-icon-tray__hint {
  color: var(--sft-text-subtle);
  letter-spacing: 0;
}

@media (prefers-reduced-motion: reduce) {
  .s-icon-tray__item {
    transition-duration: 1ms;
  }
}
</style>
