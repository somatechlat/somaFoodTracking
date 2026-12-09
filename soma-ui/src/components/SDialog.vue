<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref, useId, watch } from 'vue'
import { useSomaI18n } from '../i18n'

interface SDialogProps {
  open: boolean
  title: string
  description?: string
  /** Escape and backdrop-click close the dialog. */
  dismissible?: boolean
  /** Show the header close button. */
  closeable?: boolean
}

const props = withDefaults(defineProps<SDialogProps>(), {
  open: false,
  description: undefined,
  dismissible: true,
  closeable: true,
})

const emit = defineEmits<{
  'update:open': [open: boolean]
}>()

const { t } = useSomaI18n()

const uid = useId()
const titleId = `${uid}-title`
const descriptionId = `${uid}-description`

const dialogRef = ref<HTMLElement | null>(null)
let previouslyFocused: HTMLElement | null = null
let savedOverflow = ''
let scrollLocked = false

const FOCUSABLE_SELECTOR = [
  'a[href]',
  'button:not([disabled])',
  'input:not([disabled])',
  'select:not([disabled])',
  'textarea:not([disabled])',
  '[tabindex]:not([tabindex="-1"])',
].join(', ')

function focusableItems(): HTMLElement[] {
  const root = dialogRef.value
  if (!root) return []
  return Array.from(root.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)).filter(
    (el) => !el.hasAttribute('disabled') && el.tabIndex !== -1,
  )
}

function requestClose(): void {
  emit('update:open', false)
}

function onBackdrop(): void {
  if (!props.dismissible) return
  requestClose()
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape' && props.dismissible) {
    event.preventDefault()
    requestClose()
    return
  }
  if (event.key !== 'Tab') return
  // Manual focus trap: Tab cycles through the dialog's focusable elements.
  const items = focusableItems()
  const first = items[0]
  const last = items[items.length - 1]
  const root = dialogRef.value
  if (!first || !last || !root) {
    event.preventDefault()
    root?.focus()
    return
  }
  const active = document.activeElement
  if (event.shiftKey) {
    if (active === first || !root.contains(active)) {
      event.preventDefault()
      last.focus()
    }
  } else if (active === last || !root.contains(active)) {
    event.preventDefault()
    first.focus()
  }
}

function lockScroll(): void {
  if (scrollLocked) return
  scrollLocked = true
  savedOverflow = document.body.style.overflow
  document.body.style.overflow = 'hidden'
}

function unlockScroll(): void {
  if (!scrollLocked) return
  scrollLocked = false
  document.body.style.overflow = savedOverflow
}

function restoreFocus(): void {
  const target = previouslyFocused
  previouslyFocused = null
  target?.focus()
}

watch(
  () => props.open,
  async (open) => {
    if (open) {
      previouslyFocused =
        document.activeElement instanceof HTMLElement ? document.activeElement : null
      lockScroll()
      await nextTick()
      dialogRef.value?.focus()
    } else {
      unlockScroll()
      restoreFocus()
    }
  },
  { immediate: true },
)

onBeforeUnmount(() => {
  unlockScroll()
})
</script>

<template>
  <div v-if="props.open" class="s-dialog" @mousedown.self="onBackdrop">
    <div
      ref="dialogRef"
      class="s-dialog__panel"
      role="dialog"
      aria-modal="true"
      :aria-labelledby="titleId"
      :aria-describedby="props.description ? descriptionId : undefined"
      tabindex="-1"
      @keydown="onKeydown"
    >
      <header class="s-dialog__header">
        <h2 :id="titleId" class="s-dialog__title">{{ props.title }}</h2>
        <button
          v-if="props.closeable"
          type="button"
          class="s-dialog__close s-focus-ring"
          :aria-label="t('close')"
          @click="requestClose"
        >
          <svg viewBox="0 0 16 16" aria-hidden="true" focusable="false">
            <path
              d="m4.5 4.5 7 7m0-7-7 7"
              fill="none"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linecap="round"
            />
          </svg>
        </button>
      </header>
      <p v-if="props.description" :id="descriptionId" class="s-dialog__description">
        {{ props.description }}
      </p>
      <div class="s-dialog__body">
        <slot />
      </div>
      <footer v-if="$slots.actions" class="s-dialog__actions">
        <slot name="actions" />
      </footer>
    </div>
  </div>
</template>

<style scoped>
.s-dialog {
  position: fixed;
  inset: 0;
  z-index: var(--sft-z-dialog);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--sft-space-4);
  background: var(--sft-overlay);
}

.s-dialog__panel {
  width: min(560px, 100%);
  max-height: calc(100vh - 2 * var(--sft-space-4));
  overflow-y: auto;
  background: var(--sft-chrome);
  border: 1px solid var(--sft-chrome-border);
  border-radius: var(--sft-radius-card);
  box-shadow: var(--sft-shadow-card);
  padding: var(--sft-space-5);
}

.s-dialog__panel:focus {
  outline: none;
}

.s-dialog__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--sft-space-3);
}

.s-dialog__title {
  margin: 0;
  font-family: var(--sft-font-display);
  font-size: var(--sft-font-size-xl);
  font-weight: var(--sft-weight-bold);
  letter-spacing: var(--sft-tracking-display);
  line-height: var(--sft-leading-tight);
  color: var(--sft-text);
}

.s-dialog__close {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  padding: 0;
  background: transparent;
  border: 1px solid var(--sft-border);
  border-radius: var(--sft-radius-pill);
  color: var(--sft-text-muted);
  cursor: pointer;
  transition:
    background-color var(--sft-duration-fast) var(--sft-ease),
    color var(--sft-duration-fast) var(--sft-ease);
}

.s-dialog__close svg {
  width: 12px;
  height: 12px;
}

.s-dialog__close:hover {
  background: var(--sft-hover-tint);
  color: var(--sft-text);
}

.s-dialog__description {
  margin: var(--sft-space-2) 0 0;
  font-family: var(--sft-font-sans);
  font-size: var(--sft-font-size-sm);
  line-height: var(--sft-leading-normal);
  color: var(--sft-text-muted);
}

.s-dialog__body {
  margin-top: var(--sft-space-4);
  font-family: var(--sft-font-sans);
  font-size: var(--sft-font-size-sm);
  color: var(--sft-text);
}

.s-dialog__actions {
  display: flex;
  justify-content: flex-end;
  gap: var(--sft-space-2);
  margin-top: var(--sft-space-5);
}
</style>
