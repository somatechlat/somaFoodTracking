<script setup lang="ts">
import { computed } from 'vue'

interface SSectionLabelProps {
  /** Label text; pass a translated string. */
  label?: string
  /** Element the label is rendered as. */
  as?: 'p' | 'h2' | 'h3' | 'h4'
}

const props = withDefaults(defineProps<SSectionLabelProps>(), {
  label: undefined,
  as: 'h2',
})

const Tag = computed(() => props.as)
</script>

<template>
  <div class="s-section-label-row">
    <!-- §2.2: 11px font-black uppercase, 0.5em tracking, brand, preceded by a
         1px x 64px brand rule. -->
    <span class="s-section-label__rule" aria-hidden="true"></span>
    <component :is="Tag" class="s-section-label">
      <slot>{{ props.label }}</slot>
    </component>
  </div>
</template>

<style scoped>
.s-section-label-row {
  display: inline-flex;
  align-items: center;
  gap: var(--sft-space-3);
}

.s-section-label__rule {
  display: block;
  width: 64px;
  height: 1px;
  flex: none;
  background: var(--sft-accent);
}
</style>
