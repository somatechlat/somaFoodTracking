<script setup lang="ts">
/**
 * Settings — password card (REQ-UI-05): local credential change through the
 * Django auth hashers + the G-SEC-07 policy path (SomaUser.set_password_checked
 * is the only local password write path). Known refusals come back as catalog
 * keys; policy detail renders verbatim as data.
 */
import { ref } from "vue";
import { useI18n } from "vue-i18n";
import { SButton, SCard, SField, SInput, useToast } from "soma-ui";
import { HttpError, postJson } from "../../api";
import type { LocalizedError, SettingsWriteResponse } from "../../types";

const { t } = useI18n();
const toast = useToast();

const current = ref("");
const next = ref("");
const confirm = ref("");
const busy = ref(false);
const errors = ref<LocalizedError[]>([]);

async function submit(): Promise<void> {
  if (next.value !== confirm.value) {
    errors.value = [{ key: "settings.password.errors.confirmMismatch" }];
    return;
  }
  busy.value = true;
  errors.value = [];
  try {
    const response = await postJson<SettingsWriteResponse>("/core/console/settings/password", {
      currentPassword: current.value,
      newPassword: next.value,
    });
    if (response.ok) {
      current.value = "";
      next.value = "";
      confirm.value = "";
      toast.success(t("settings.password.toastSaved"));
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
  <SCard :title="t('settings.password.title')" :subtitle="t('settings.password.lead')" variant="panel">
    <form class="flex flex-col gap-4" @submit.prevent="submit">
      <SField :label="t('settings.password.current')" for="set-password-current">
        <SInput id="set-password-current" v-model="current" type="password" name="currentPassword" />
      </SField>
      <SField :label="t('settings.password.new')" for="set-password-new">
        <SInput id="set-password-new" v-model="next" type="password" name="newPassword" />
      </SField>
      <SField :label="t('settings.password.confirm')" for="set-password-confirm">
        <SInput id="set-password-confirm" v-model="confirm" type="password" name="confirmPassword" />
      </SField>
      <ul v-if="errors.length" class="flex flex-col gap-1" role="alert">
        <li v-for="(error, index) in errors" :key="index" class="text-sm text-danger">
          {{ t(error.key, error.params ?? {}) }}
        </li>
      </ul>
      <div class="flex justify-end">
        <SButton type="submit" variant="cta" :loading="busy">
          {{ t("settings.password.submit") }}
        </SButton>
      </div>
    </form>
  </SCard>
</template>
