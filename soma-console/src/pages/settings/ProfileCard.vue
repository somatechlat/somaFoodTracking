<script setup lang="ts">
/**
 * Settings — profile card (REQ-UI-05): the acting user's own identity.
 * Username is the account key (read-only); display name and email are saved
 * through the settings JSON endpoint; the role badge comes from the domain
 * role vocabulary with the catalog label for known codes (raw code = data
 * fallback). Password changes live in PasswordCard.
 */
import { computed, ref } from "vue";
import { useI18n } from "vue-i18n";
import { router } from "@inertiajs/vue3";
import { SBadge, SButton, SCard, SField, SInput, useToast } from "soma-ui";
import { HttpError, postJson } from "../../api";
import type { LocalizedError, SettingsProfile, SettingsWriteResponse } from "../../types";

const props = defineProps<{ profile: SettingsProfile }>();

const { t, te } = useI18n();
const toast = useToast();

const displayName = ref(props.profile.displayName);
const email = ref(props.profile.email);
const busy = ref(false);
const errors = ref<LocalizedError[]>([]);

const roleLabel = computed(() => {
  if (props.profile.isSuperuser) return t("shell.sysAdmin");
  const key = `settings.profile.roles.${props.profile.role}`;
  return te(key) ? t(key) : props.profile.role; // unknown code renders as data
});

async function save(): Promise<void> {
  busy.value = true;
  errors.value = [];
  try {
    const response = await postJson<SettingsWriteResponse>("/core/console/settings/profile", {
      displayName: displayName.value,
      email: email.value,
    });
    if (response.ok) {
      toast.success(t("settings.profile.toastSaved"));
      // Refresh the shared props so the chrome shows the saved display name.
      router.reload();
    } else {
      errors.value = response.errors ?? [{ key: "settings.errors.requestFailed" }];
      toast.error(t("settings.errors.toastError"));
    }
  } catch (error) {
    errors.value = [
      { key: error instanceof HttpError ? "settings.errors.requestFailed" : "settings.errors.transport" },
    ];
    toast.error(t("settings.errors.toastError"));
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <SCard :title="t('settings.profile.title')" :subtitle="t('settings.profile.lead')" variant="panel">
    <form class="flex flex-col gap-4" @submit.prevent="save">
      <SField :label="t('settings.profile.username')" for="set-username">
        <SInput id="set-username" :model-value="props.profile.username" name="username" disabled />
      </SField>
      <SField :label="t('settings.profile.displayName')" for="set-display-name">
        <SInput id="set-display-name" v-model="displayName" name="displayName" />
      </SField>
      <SField :label="t('settings.profile.email')" for="set-email">
        <SInput id="set-email" v-model="email" name="email" />
      </SField>
      <div class="flex items-center gap-3">
        <span class="text-sm text-muted">{{ t("settings.profile.role") }}</span>
        <SBadge :tone="props.profile.isSuperuser ? 'ok' : 'neutral'">{{ roleLabel }}</SBadge>
      </div>
      <ul v-if="errors.length" class="flex flex-col gap-1" role="alert">
        <li v-for="(error, index) in errors" :key="index" class="text-sm text-danger">
          {{ t(error.key, error.params ?? {}) }}
        </li>
      </ul>
      <div class="flex justify-end">
        <SButton type="submit" variant="cta" :loading="busy">
          {{ t("settings.profile.save") }}
        </SButton>
      </div>
    </form>
  </SCard>
</template>
