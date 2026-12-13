import { useEffect, useState } from "react";
import { ApiError } from "../api";

export interface ApiState<T> {
  data: T | null;
  error: string | null;
  loading: boolean;
  reload: () => void;
}

// An online free server that went to sleep answers nothing for about a minute.
// For a remote API we keep trying quietly; for a local API we fail straight away.
const API_URL = (import.meta.env.VITE_API_URL as string | undefined) ?? "http://127.0.0.1:8000";
const REMOTE_API = !/^https?:\/\/(localhost|127\.0\.0\.1)/.test(API_URL);
const WAKE_RETRIES = REMOTE_API ? 14 : 0;
const WAKE_DELAY_MS = 5000;

/** Load data from the API; reloads when `deps` change. Old data stays visible while new data loads. */
export function useApi<T>(loader: () => Promise<T>, deps: readonly unknown[]): ApiState<T> {
  const [state, setState] = useState<{ data: T | null; error: string | null; loading: boolean }>({
    data: null,
    error: null,
    loading: true,
  });
  const [tick, setTick] = useState(0);

  useEffect(() => {
    let cancelled = false;
    let timer = 0;
    setState((previous) => ({ ...previous, loading: true, error: null }));

    const attempt = (count: number) => {
      loader()
        .then((data) => {
          if (!cancelled) setState({ data, error: null, loading: false });
        })
        .catch((error: unknown) => {
          if (cancelled) return;
          if (error instanceof ApiError && error.status === 0 && count < WAKE_RETRIES) {
            timer = window.setTimeout(() => attempt(count + 1), WAKE_DELAY_MS);
            return;
          }
          setState({ data: null, error: error instanceof Error ? error.message : "Something went wrong", loading: false });
        });
    };
    attempt(0);

    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);

  return { ...state, reload: () => setTick((n) => n + 1) };
}

/** Wait `delay` ms after the value stops changing (used for the search box). */
export function useDebounced<T>(value: T, delay = 350): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const id = window.setTimeout(() => setDebounced(value), delay);
    return () => window.clearTimeout(id);
  }, [value, delay]);
  return debounced;
}

/** false at first, true a moment later: lets bars and donuts animate in from zero. */
export function useReady(delay = 80): boolean {
  const [ready, setReady] = useState(false);
  useEffect(() => {
    const id = window.setTimeout(() => setReady(true), delay);
    return () => window.clearTimeout(id);
  }, [delay]);
  return ready;
}

/** Animate a number from 0 up to `target`. */
export function useCountUp(target: number, duration = 900): number {
  const [value, setValue] = useState(0);
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setValue(target);
      return;
    }
    let frame = 0;
    const start = performance.now();
    const tick = (now: number) => {
      const progress = Math.min(1, (now - start) / duration);
      setValue(target * (1 - Math.pow(1 - progress, 3)));
      if (progress < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [target, duration]);
  return value;
}

function readRoute(): string {
  return window.location.hash.replace(/^#/, "") || "/";
}

/** A tiny router: pages live at #/jobs, #/predict ... (works on any static host). */
export function useHashRoute(): string {
  const [route, setRoute] = useState(readRoute);
  useEffect(() => {
    const onChange = () => {
      setRoute(readRoute());
      window.scrollTo({ top: 0 });
    };
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  return route;
}