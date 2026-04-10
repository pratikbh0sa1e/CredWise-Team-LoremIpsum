import { initializeApp } from "firebase/app";
import {
  getAuth,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  signInWithPopup,
  GoogleAuthProvider,
  signOut,
  updateProfile,
} from "firebase/auth";
import { getPerformance, trace } from "firebase/performance";

// TODO: Replace with your Firebase project config from Firebase Console
// Project Settings → Your apps → Web app → firebaseConfig
const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET,
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
};

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);

// Firebase Performance Monitoring
// Only initialize in production to avoid dev noise
let perf = null;
if (import.meta.env.PROD) {
  try {
    perf = getPerformance(app);
  } catch (e) {
    console.warn("Firebase Performance not available:", e);
  }
}
export { perf };

/**
 * Start a custom performance trace.
 * Returns a trace object with .stop() method.
 * Safe no-op if Performance is not initialized.
 */
export function startTrace(traceName) {
  if (!perf)
    return { stop: () => {}, putAttribute: () => {}, putMetric: () => {} };
  try {
    const t = trace(perf, traceName);
    t.start();
    return t;
  } catch (e) {
    return { stop: () => {}, putAttribute: () => {}, putMetric: () => {} };
  }
}

const googleProvider = new GoogleAuthProvider();
googleProvider.setCustomParameters({ prompt: "select_account" });

/**
 * Sign in with email/password via Firebase, return ID token
 */
export async function firebaseEmailLogin(email, password) {
  const result = await signInWithEmailAndPassword(auth, email, password);
  const idToken = await result.user.getIdToken();
  return { idToken, user: result.user };
}

/**
 * Sign up with email/password via Firebase, return ID token
 */
export async function firebaseEmailSignup(email, password, fullName) {
  const result = await createUserWithEmailAndPassword(auth, email, password);
  // Set display name
  await updateProfile(result.user, { displayName: fullName });
  const idToken = await result.user.getIdToken();
  return { idToken, user: result.user };
}

/**
 * Sign in with Google popup, return ID token
 */
export async function firebaseGoogleLogin() {
  const result = await signInWithPopup(auth, googleProvider);
  const idToken = await result.user.getIdToken();
  return { idToken, user: result.user };
}

/**
 * Sign out from Firebase
 */
export async function firebaseSignOut() {
  await signOut(auth);
}
