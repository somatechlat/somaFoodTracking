<script setup lang="ts">
import { useSomaI18n } from '../i18n'
import { useToast } from './toast'

const { t } = useSomaI18n()
const store = useToast()
const toasts = store.toasts
</script>

<template>
  <div class="s-toast-viewport" aria-live="polite">
    <div
      v-for="toast in toasts"
      :key="toast.id"
      class="s-toast"
      :class="`s-toast--${toast.tone}`"
      :role="toast.tone === 'error' ? 'alert' : 'status'"
    >
      <span class="s-toast__message">{{ toast.message }}</span>
      <button
        type="button"
        class="s-toast__close s-focus-ring"
        :aria-label="t('toastDismiss')"
        @click="store.dismiss(toast.id)"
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
    </div>
  </div>
</template>

<style scoped>
.s-toast-viewport {
  position: fixed;
  top: var(--sft-space-4);
  right: var(--sft-space-4);
  z-index: var(--sft-z-toast);
  display: flex;
  flex-direction: column;
  gap: var(--sft-space-2);
  width: min(360px, calc(100vw - 2 * var(--sft-space-4)));
  font-family: var(--sft-font-sans);
}

.s-toast {
  display: flex;
  align-items: flex-start;
  gap: var(--sft-space-2);
  padding: var(--sft-space-3) var(--sft-space-3) var(--sft-space-3) var(--sft-space-4);
  background: var(--sft-chrome);
  border: 1px solid var(--sft-chrome-border);
  border-left: 3px solid var(--sft-border-strong);
  border-radius: var(--sft-radius-card-sm);
  box-shadow: var(--sft-shadow-card);
  transition:
    transform var(--sft-duration-base) var(--sft-ease),
    opacity var(--sft-duration-base) var(--sft-ease);
}

.s-toast--success {
  border-left-color: var(--sft-ok);
}

.s-toast--error {
  border-left-color: var(--sft-danger);
}

.s-toast--info {
  border-left-color: var(--sft-accent);
}

.s-toast__message {
  flex: 1 1 auto;
  font-family: var(--sft-font-sans);
  font-size: var(--sft-font-size-sm);
  line-height: var(--sft-leading-normal);
  color: var(--sft-text);
}

.s-toast__close {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  padding: 0;
  background: transparent;
  border: none;
  border-radius: var(--sft-radius-pill);
  color: var(--sft-text-muted);
  cursor: pointer;
  transition:
    background-color var(--sft-duration-fast) var(--sft-ease),
    color var(--sft-duration-fast) var(--sft-ease);
}

.s-toast__close svg {
  width: 12px;
  height: 12px;
}

.s-toast__close:hover {
  background: var(--sft-hover-tint);
  color: var(--sft-text);
}
</style>
