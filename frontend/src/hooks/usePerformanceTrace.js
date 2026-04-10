/**
 * usePerformanceTrace
 * Hook for measuring component/operation performance with Firebase.
 *
 * Usage:
 *   const { startTrace, stopTrace } = usePerformanceTrace("ai_response_time");
 *   startTrace();
 *   await fetchAIResponse();
 *   stopTrace();
 */
import { useRef, useCallback } from "react";
import { startTrace } from "../lib/firebase";

export function usePerformanceTrace(traceName) {
  const traceRef = useRef(null);

  const start = useCallback(() => {
    traceRef.current = startTrace(traceName);
  }, [traceName]);

  const stop = useCallback((attributes = {}) => {
    if (!traceRef.current) return;
    try {
      Object.entries(attributes).forEach(([key, val]) => {
        traceRef.current.putAttribute(key, String(val));
      });
      traceRef.current.stop();
    } catch (e) {
      // silently ignore
    }
    traceRef.current = null;
  }, []);

  return { startTrace: start, stopTrace: stop };
}
