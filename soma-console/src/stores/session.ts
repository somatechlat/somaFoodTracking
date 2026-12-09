import { defineStore } from "pinia";
import type { AppLocale, SharedProps, SharedTenant, SharedUser } from "../types";

/**
 * Session state for the console chrome (SFT-38 §1: Pinia, sparingly —
 * session/tenant/locale only; server data flows through Inertia props).
 */
export const useSessionStore = defineStore("session", {
  state: (): { user: SharedUser | null; locale: AppLocale } => ({
    user: null,
    locale: "en",
  }),
  getters: {
    tenant(state): SharedTenant | null {
      return state.user?.tenant ?? null;
    },
    displayName(state): string {
      return state.user?.displayName || state.user?.username || "";
    },
  },
  actions: {
    /** Mirror the server-side shared props into the chrome state. */
    hydrate(props: SharedProps): void {
      this.user = props.user;
      this.locale = props.locale;
    },
  },
});
