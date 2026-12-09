import { inject, ref, type InjectionKey, type Ref } from 'vue'
import type { ToastItem, ToastTone } from '../types'

/** The toast API returned by useToast(). */
export interface ToastStore {
  /** Currently displayed toasts (oldest first). */
  toasts: Ref<ToastItem[]>
  /** Show a success toast. Returns its id. */
  success(message: string): string
  /** Show an error toast. Returns its id. */
  error(message: string): string
  /** Show an info toast. Returns its id. */
  info(message: string): string
  /** Dismiss one toast by id. */
  dismiss(id: string): void
  /** Dismiss every toast. */
  clear(): void
  /** Cancel all pending timers and clear toasts (call on host unmount). */
  dispose(): void
}

export interface ToastStoreOptions {
  /** Auto-dismiss delay in ms. `0` keeps toasts until dismissed manually. */
  duration?: number
  /** Maximum number of stacked toasts; the oldest are dismissed beyond it. */
  max?: number
}

/** Provide/inject key for the toast store used by useToast() and SToast. */
export const toastKey: InjectionKey<ToastStore> = Symbol('soma-ui-toast')

const DEFAULT_DURATION = 5000
const DEFAULT_MAX = 5

/** Creates an independent toast store (one per app via the SomaUi plugin). */
export function createToastStore(options: ToastStoreOptions = {}): ToastStore {
  const duration = options.duration ?? DEFAULT_DURATION
  const max = options.max ?? DEFAULT_MAX
  const toasts = ref<ToastItem[]>([])
  const timers = new Map<string, ReturnType<typeof setTimeout>>()
  let seq = 0

  function dismiss(id: string): void {
    const timer = timers.get(id)
    if (timer !== undefined) {
      clearTimeout(timer)
      timers.delete(id)
    }
    toasts.value = toasts.value.filter((toast) => toast.id !== id)
  }

  function schedule(id: string, ttl: number): void {
    if (ttl <= 0) return
    const timer = setTimeout(() => {
      timers.delete(id)
      dismiss(id)
    }, ttl)
    timers.set(id, timer)
  }

  function push(tone: ToastTone, message: string): string {
    seq += 1
    const id = `sft-toast-${seq}`
    toasts.value = [...toasts.value, { id, tone, message }]
    while (toasts.value.length > max) {
      const oldest = toasts.value[0]
      if (!oldest) break
      dismiss(oldest.id)
    }
    schedule(id, duration)
    return id
  }

  function clear(): void {
    for (const timer of timers.values()) clearTimeout(timer)
    timers.clear()
    toasts.value = []
  }

  return {
    toasts,
    success: (message) => push('success', message),
    error: (message) => push('error', message),
    info: (message) => push('info', message),
    dismiss,
    clear,
    dispose: clear,
  }
}

/**
 * Fallback store so useToast() and <SToast /> work even without the SomaUi
 * plugin (e.g. in isolated tests or small standalone pages).
 */
export const defaultToastStore: ToastStore = createToastStore()

/**
 * Returns the toast store in app scope. Call `useToast().success/error/info(msg)`
 * from anywhere below an `<SToast />` host (or the SomaUi plugin provider).
 */
export function useToast(): ToastStore {
  return inject(toastKey, defaultToastStore)
}
