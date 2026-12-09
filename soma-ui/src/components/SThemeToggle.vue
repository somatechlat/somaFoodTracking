<script setup lang="ts">
import { computed } from 'vue'
import { useSomaI18n } from '../i18n'
import type { STheme } from '../types'

interface SThemeToggleProps {
  /** Controlled theme. The toggle never touches the document root itself. */
  modelValue: STheme
  /** Group label; defaults to the translated `themeGroup` string. */
  label?: string
  /**
   * Moon/sun tray: hides the text visually (it stays as the accessible name)
   * and compacts the pills for icon-only placement, e.g. the Settings screen.
   */
  iconOnly?: boolean
  disabled?: boolean
}

const props = withDefaults(defineProps<SThemeToggleProps>(), {
  label: undefined,
  iconOnly: false,
  disabled: false,
})

const emit = defineEmits<{
  'update:modelValue': [theme: STheme]
  themeChange: [theme: STheme]
}>()

const { t } = useSomaI18n()

const THEMES: readonly STheme[] = ['dark', 'light'] as const

/** Sliding pill index: 0 for dark, 1 for light (no DOM measurement). */
const activeIndex = computed(() => THEMES.indexOf(props.modelValue))

/**
 * Group label comes either from the `label` prop (a translated string from
 * the host) or from the shipped catalog — never from an inline literal.
 */
const groupAttrs = computed<Record<string, unknown>>(() => {
  const merged: Record<string, unknown> = {
    'aria-label': props.label ?? t('themeGroup'),
  }
  return merged
})

function optionLabel(theme: STheme): string {
  return theme === 'dark' ? t('themeDark') : t('themeLight')
}

function select(theme: STheme): void {
  if (props.disabled || theme === props.modelValue) return
  emit('update:modelValue', theme)
  emit('themeChange', theme)
}

function onKeydown(event: KeyboardEvent): void {
  const forward = event.key === 'ArrowRight' || event.key === 'ArrowDown'
  const backward = event.key === 'ArrowLeft' || event.key === 'ArrowUp'
  if (!forward && !backward) return
  event.preventDefault()
  const nextIndex = (activeIndex.value + (forward ? 1 : THEMES.length - 1)) % THEMES.length
  const next = THEMES[nextIndex]
  if (next !== undefined) select(next)
}
</script>

<template>
  <div
    class="s-theme-toggle"
    :class="{ 'is-icon-only': props.iconOnly }"
    role="radiogroup"
    v-bind="groupAttrs"
    :style="{ '--sft-active-index': String(activeIndex) }"
    @keydown="onKeydown"
  >
    <span class="s-theme-toggle__pill" aria-hidden="true"></span>
    <button
      v-for="theme in THEMES"
      :key="theme"
      type="button"
      class="s-theme-toggle__option"
      :class="{ 'is-active': theme === props.modelValue }"
      role="radio"
      :aria-checked="theme === props.modelValue ? 'true' : 'false'"
      :tabindex="theme === props.modelValue ? 0 : -1"
      :disabled="props.disabled"
      @click="select(theme)"
    >
      <!-- Decorative sun/moon glyph; the accessible name is the text label. -->
      <svg
        v-if="theme === 'dark'"
        class="s-theme-toggle__icon"
        viewBox="0 0 16 16"
        aria-hidden="true"
        focusable="false"
      >
        <path
          d="M13.2 9.6A5.6 5.6 0 0 1 6.4 2.8a5.6 5.6 0 1 0 6.8 6.8Z"
          fill="none"
          stroke="currentColor"
          stroke-width="1.4"
          stroke-linejoin="round"
        />
      </svg>
      <svg
        v-else
        class="s-theme-toggle__icon"
        viewBox="0 0 16 16"
        aria-hidden="true"
        focusable="false"
      >
        <circle cx="8" cy="8" r="3" fill="none" stroke="currentColor" stroke-width="1.4" />
        <path
          d="M8 1v1.6M8 13.4V15M15 8h-1.6M2.6 8H1M12.9 3.1l-1.1 1.1M4.2 11.8l-1.1 1.1M12.9 12.9l-1.1-1.1M4.2 4.2 3.1 3.1"
          fill="none"
          stroke="currentColor"
          stroke-width="1.4"
          stroke-linecap="round"
        />
      </svg>
      <span class="s-theme-toggle__text" :class="{ 'sr-only': props.iconOnly }">{{
        optionLabel(theme)
      }}</span>
    </button>
  </div>
</template>

<style scoped>
.s-theme-toggle {
  position: relative;
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: 1fr;
  gap: 0;
  padding: var(--sft-space-1);
  background: var(--sft-field-bg);
  border: 1px solid var(--sft-border);
  border-radius: var(--sft-radius-pill);
  /* Sliding-pill geometry, written inline by the component. */
  --sft-active-index: 0;
}

/* Sliding active pill — pure transform, equal-width columns (§2.1 motion). */
.s-theme-toggle__pill {
  position: absolute;
  top: var(--sft-space-1);
  bottom: var(--sft-space-1);
  left: var(--sft-space-1);
  width: calc((100% - 2 * var(--sft-space-1)) / 2);
  border-radius: var(--sft-radius-pill);
  background: var(--sft-accent-gradient);
  box-shadow: var(--sft-shadow-raised);
  transform: translateX(calc(var(--sft-active-index, 0) * 100%));
  transition: transform var(--sft-duration-base) var(--sft-ease);
  pointer-events: none;
}

.s-theme-toggle__option {
  position: relative;
  z-index: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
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
  cursor: pointer;
  transition:
    color var(--sft-duration-base) var(--sft-ease),
    background-color var(--sft-duration-base) var(--sft-ease);
}

.s-theme-toggle__option.is-active {
  color: var(--sft-accent-fg);
}

.s-theme-toggle__option:focus-visible {
  outline: var(--sft-focus-ring-width) solid var(--sft-focus-ring-color);
  outline-offset: var(--sft-focus-ring-offset);
}

.s-theme-toggle__option:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.s-theme-toggle__icon {
  width: 14px;
  height: 14px;
  flex: none;
}

/* Icon tray: compact square pills around the moon/sun glyphs. */
.s-theme-toggle.is-icon-only .s-theme-toggle__option {
  padding: var(--sft-space-2);
}

.s-theme-toggle.is-icon-only .s-theme-toggle__icon {
  width: 16px;
  height: 16px;
}

@media (prefers-reduced-motion: reduce) {
  .s-theme-toggle__pill {
    transition-duration: 1ms;
  }
}
</style>
