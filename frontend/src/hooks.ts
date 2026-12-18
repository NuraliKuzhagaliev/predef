import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "./api";

export interface Async<T> { data: T | null; error: ApiError | null; loading: boolean; reload: () => void }

/** Loads data and, when `poll(data)` returns a delay in ms, refreshes it until that returns 0. */
export function useAsync<T>(fn: () => Promise<T>, deps: unknown[], poll?: (d: T) => number): Async<T> {
  const [state, set] = useState<{ data: T | null; error: ApiError | null; loading: boolean }>(
    { data: null, error: null, loading: true });
  const [tick, setTick] = useState(0);
  const fnRef = useRef(fn);
  fnRef.current = fn;
  const pollRef = useRef(poll);
  pollRef.current = poll;

  useEffect(() => {
    let alive = true;
    let timer: number | undefined;
    const run = async () => {
      try {
        const data = await fnRef.current();
        if (!alive) return;
        set({ data, error: null, loading: false });
        const delay = pollRef.current?.(data) ?? 0;
        if (delay > 0) timer = window.setTimeout(run, delay);
      } catch (e) {
        if (alive) set((s) => ({ data: s.data, error: e as ApiError, loading: false }));
      }
    };
    set((s) => ({ ...s, loading: true }));
    run();
    return () => { alive = false; window.clearTimeout(timer); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);

  return { ...state, reload: useCallback(() => setTick((t) => t + 1), []) };
}
