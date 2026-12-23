import { useCallback, useEffect, useState } from "react";

import { asFailure, request, type Failure } from "./api";

type State<T> = { data?: T; failure?: Failure };

/** Load something, again on request, and every so often if refreshMs says so. */
export function useLoad<T>(path: string, refreshMs?: (data: T) => number | null) {
  const [state, setState] = useState<State<T>>({});
  const [attempt, setAttempt] = useState(0);
  const refresh = useCallback(() => setAttempt((count) => count + 1), []);

  useEffect(() => {
    let left = false;
    request<T>(path).then(
      (data) => !left && setState({ data }),
      // What is already on the screen beats an error about a refresh.
      (error) => !left && setState(({ data }) => ({ data, failure: asFailure(error) })),
    );
    return () => {
      left = true;
    };
  }, [path, attempt]);

  const wait = state.data === undefined ? null : (refreshMs?.(state.data) ?? null);
  useEffect(() => {
    if (wait === null) return;
    const timer = setTimeout(refresh, wait);
    return () => clearTimeout(timer);
  }, [state, wait, refresh]);

  const retry = useCallback(() => {
    setState({});
    refresh();
  }, [refresh]);
  return { ...state, retry, refresh };
}
