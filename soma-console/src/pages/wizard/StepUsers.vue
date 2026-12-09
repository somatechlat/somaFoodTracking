<script setup lang="ts">
/**
 * Wizard step 5 — users: the first (owner) user. The credential hand-off is
 * handled by the domain service (real SMTP when configured, console fallback
 * otherwise — never faked); the review step shows the delivery outcome.
 */
import { useI18n } from "vue-i18n";
import { SField, SInput } from "soma-ui";
import { useWizardStore } from "../../stores/wizard";

const store = useWizardStore();
const { t } = useI18n();
</script>

<template>
  <div class="flex max-w-xl flex-col gap-5">
    <p class="text-sm text-muted">{{ t("wizard.users.lead") }}</p>
    <SField
      :label="t('wizard.users.usernameLabel')"
      :hint="t('wizard.users.usernameHint')"
      for="wiz-owner-username"
    >
      <SInput
        id="wiz-owner-username"
        v-model="store.draft.owner_username"
        name="owner_username"
        :placeholder="t('wizard.users.usernamePlaceholder')"
      />
    </SField>
    <SField
      :label="t('wizard.users.emailLabel')"
      :hint="t('wizard.users.emailHint')"
      for="wiz-owner-email"
    >
      <SInput
        id="wiz-owner-email"
        v-model="store.draft.owner_email"
        type="email"
        name="owner_email"
        :placeholder="t('wizard.users.emailPlaceholder')"
      />
    </SField>
  </div>
</template>
