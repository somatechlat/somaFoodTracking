/**
 * Language preference round-trip (SFT-38 §3).
 *
 * Posts to Django's built-in `set_language` view (`/i18n/setlang/` — wired in
 * somafoodtracking/urls.py): the response sets the `django_language` cookie and
 * `LanguagePreferenceMiddleware` (apps/core/i18n.py) stores the choice on the
 * signed-in SomaUser, so the preference survives sessions and devices. The
 * form is a plain POST on purpose — the redirect target re-renders the page
 * with the new locale through the normal Django request cycle. The CSRF token
 * comes from the cookie the inertia-django middleware guarantees on every
 * response. Shared by the app-chrome switcher and the Settings picker.
 */
import type { AppLocale } from "../types";

function csrfToken(): string {
  const match = /(?:^|;\s*)csrftoken=([^;]*)/.exec(document.cookie);
  return match?.[1] ? decodeURIComponent(match[1]) : "";
}

/** Switch the UI language (no-op when `code` is already active). */
export function switchLanguage(code: AppLocale, current: AppLocale): void {
  if (code === current) return;
  const form = document.createElement("form");
  form.method = "post";
  form.action = "/i18n/setlang/";
  form.hidden = true;
  const fields: Record<string, string> = {
    csrfmiddlewaretoken: csrfToken(),
    language: code,
    next: window.location.pathname + window.location.search,
  };
  for (const [name, value] of Object.entries(fields)) {
    const input = document.createElement("input");
    input.type = "hidden";
    input.name = name;
    input.value = value;
    form.appendChild(input);
  }
  document.body.appendChild(form);
  form.submit();
}
