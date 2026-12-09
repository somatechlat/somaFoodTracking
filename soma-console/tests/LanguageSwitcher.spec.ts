/**
 * LanguageSwitcher tests (SFT-38 §3): the EN | ES switcher posts to Django's
 * built-in set_language view (/i18n/setlang/) with the CSRF cookie token, so
 * the django_language cookie and the SomaUser preference move together
 * (apps/core/i18n.py LanguagePreferenceMiddleware).
 */
import { afterEach, describe, expect, it, vi, type MockInstance } from "vitest";
import { mount } from "@vue/test-utils";
import { SomaUi } from "soma-ui";
import LanguageSwitcher from "../src/shell/LanguageSwitcher.vue";
import { i18n, installLocale } from "../src/i18n";

let submitSpy: MockInstance | undefined;

afterEach(() => {
  submitSpy?.mockRestore();
  submitSpy = undefined;
  document.body.querySelectorAll("form").forEach((form) => form.remove());
  document.cookie = "csrftoken=; expires=Thu, 01 Jan 1970 00:00:00 GMT";
});

async function mountSwitcher(locale: "en" | "es") {
  await installLocale(locale);
  return mount(LanguageSwitcher, {
    props: { locale },
    global: { plugins: [i18n, [SomaUi, { i18n }]] },
  });
}

describe("LanguageSwitcher", () => {
  it("posts the chosen language to the built-in set_language view", async () => {
    document.cookie = "csrftoken=test-token";
    submitSpy = vi
      .spyOn(HTMLFormElement.prototype, "submit")
      .mockImplementation(() => undefined);
    const wrapper = await mountSwitcher("en");

    const buttons = wrapper.findAll("button");
    expect(wrapper.text()).toContain("English");
    expect(wrapper.text()).toContain("Español");
    expect(buttons[0]?.attributes("aria-pressed")).toBe("true");
    expect(buttons[1]?.attributes("aria-pressed")).toBe("false");
    expect(buttons[0]?.attributes("lang")).toBe("en");
    expect(buttons[1]?.attributes("lang")).toBe("es");

    await buttons[1]?.trigger("click"); // switch to Español
    expect(submitSpy).toHaveBeenCalledTimes(1);

    const form = document.body.querySelector<HTMLFormElement>("form");
    expect(form?.action).toContain("/i18n/setlang/");
    expect(form?.method).toBe("post");
    const values = Object.fromEntries(
      Array.from(form?.querySelectorAll<HTMLInputElement>("input") ?? [], (input) => [
        input.name,
        input.value,
      ]),
    );
    expect(values.csrfmiddlewaretoken).toBe("test-token");
    expect(values.language).toBe("es");
    expect(values.next).toBe(window.location.pathname + window.location.search);
  });

  it("does nothing when the active language is chosen again", async () => {
    submitSpy = vi
      .spyOn(HTMLFormElement.prototype, "submit")
      .mockImplementation(() => undefined);
    const wrapper = await mountSwitcher("en");
    await wrapper.findAll("button")[0]?.trigger("click"); // en while locale=en
    expect(submitSpy).not.toHaveBeenCalled();
    expect(document.body.querySelector("form")).toBeNull();
  });
});
