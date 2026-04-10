/**
 * useRecaptcha
 * Wraps reCAPTCHA v3 token generation.
 * Returns a function that gets a fresh token for a given action.
 *
 * Usage:
 *   const getToken = useRecaptcha();
 *   const token = await getToken("login");
 *   // send token to backend for verification
 */
import { useGoogleReCaptcha } from "react-google-recaptcha-v3";
import { useCallback } from "react";

export function useRecaptcha() {
  const { executeRecaptcha } = useGoogleReCaptcha();

  const getToken = useCallback(
    async (action = "submit") => {
      if (!executeRecaptcha) {
        console.warn("reCAPTCHA not ready");
        return null;
      }
      try {
        return await executeRecaptcha(action);
      } catch (e) {
        console.warn("reCAPTCHA token error:", e);
        return null;
      }
    },
    [executeRecaptcha],
  );

  return getToken;
}
