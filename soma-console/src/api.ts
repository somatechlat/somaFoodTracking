/**
 * Typed JSON transport for the console's Django JSON handlers (SFT-38 §1).
 *
 * Page navigation goes through Inertia; the wizard's lookup/save handlers are
 * plain JSON endpoints beside it (state stays client-side across steps), so
 * they use fetch with Django's CSRF cookie/header pair — the same contract the
 * Inertia client is configured with in main.ts.
 */

/** Django's CSRF cookie name (set by the inertia-django middleware). */
function csrfToken(): string {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match?.[1] ?? "";
}

export class HttpError extends Error {
  readonly status: number;

  constructor(status: number) {
    super(`HTTP ${status}`);
    this.name = "HttpError";
    this.status = status;
  }
}

/** POST a JSON body and parse the JSON response (throws HttpError off 2xx). */
export async function postJson<T>(url: string, body: unknown): Promise<T> {
  const response = await fetch(url, {
    method: "POST",
    credentials: "same-origin",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": csrfToken(),
    },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    throw new HttpError(response.status);
  }
  return (await response.json()) as T;
}
