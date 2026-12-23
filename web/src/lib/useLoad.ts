import { useCallback, useEffect, useState } from "react";

import { asFailure, request, type Failure } from "./api";

type State<T> = { data?: T; failure?: Failure };

/** Load something once, and again on request after a failure. */
export function useLoad<T>(path: string) {
  const [state, setState] = useState<State<T>>({});
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let left = false;
    request<T>(path).then(
      (data) => !left && setState({ data }),
      (error) => !left && setState({ failure: asFailure(error) }),
    );
    return () => {
      left = true;
    };
  }, [path, attempt]);

  const retry = useCallback(() => {
    setState({});
    setAttempt((count) => count + 1);
  }, []);
  return { ...state, retry };
}
