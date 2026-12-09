import { initializeApp } from "https://www.gstatic.com/firebasejs/10.14.1/firebase-app.js";
import {
  GoogleAuthProvider,
  createUserWithEmailAndPassword,
  getAuth,
  signInWithEmailAndPassword,
  signInWithPopup,
  updateProfile,
} from "https://www.gstatic.com/firebasejs/10.14.1/firebase-auth.js";

const app = initializeApp(window.FIREBASE_CONFIG);
const auth = getAuth(app);
const googleProvider = new GoogleAuthProvider();

const errorBox = document.getElementById("auth-error");
const statusBox = document.getElementById("auth-status");
const statusText = document.getElementById("auth-status-text");
const form = document.querySelector("form");
const googleBtn = document.getElementById("google-signin-btn");
const submitBtn = document.getElementById("submit-btn");

function showError(msg) {
  hideStatus();
  errorBox.textContent = msg;
  errorBox.classList.remove("hidden");
}

function clearError() {
  errorBox.textContent = "";
  errorBox.classList.add("hidden");
}

function showStatus(msg) {
  if (!statusBox || !statusText) return;
  statusText.textContent = msg;
  statusBox.classList.remove("hidden");
}

function hideStatus() {
  if (!statusBox) return;
  statusBox.classList.add("hidden");
}

function setBusy(isBusy) {
  if (submitBtn) submitBtn.disabled = isBusy;
  if (googleBtn) googleBtn.disabled = isBusy;
}

async function exchangeTokenForSession(user, forceRefresh = false) {
  showStatus("Verifying session and loading your check-in profile...");
  const idToken = await user.getIdToken(forceRefresh);
  const resp = await fetch("/auth/session", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ idToken }),
  });
  const data = await resp.json();
  if (!resp.ok || !data.ok) {
    throw new Error(data.error || "Failed to establish server session.");
  }
  showStatus("Redirecting to your screening workspace...");
  window.location.href = data.redirect;
}

function formatAuthError(err) {
  const code = err && err.code ? err.code : "";
  if (code === "auth/operation-not-allowed") {
    return "This sign-in method is not enabled yet in Firebase Console -> Authentication -> Sign-in method.";
  }
  if (code === "auth/unauthorized-domain") {
    if (window.location.hostname === "127.0.0.1") {
      return "Domain '127.0.0.1' is not authorized in Firebase Console. Open http://localhost:" + (window.location.port || "5000") + " instead, or add '127.0.0.1' under Firebase Console -> Authentication -> Settings -> Authorized domains.";
    }
    return `Domain '${window.location.hostname}' is not authorized in Firebase Console -> Authentication -> Settings -> Authorized domains.`;
  }
  if (code === "auth/popup-closed-by-user") {
    return "Google sign-in popup was closed before finishing.";
  }
  return (err && err.message) || "Authentication failed.";
}

if (form) {
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearError();
    setBusy(true);

    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    try {
      let cred;
      let forceRefresh = false;
      if (window.AUTH_PAGE_TYPE === "signup") {
        showStatus("Creating your Firebase account...");
        const displayName = document.getElementById("name").value.trim();
        cred = await createUserWithEmailAndPassword(auth, email, password);
        if (displayName) {
          showStatus("Saving your display profile...");
          await updateProfile(cred.user, { displayName });
          forceRefresh = true;
        }
      } else {
        showStatus("Authenticating with Firebase...");
        cred = await signInWithEmailAndPassword(auth, email, password);
      }
      await exchangeTokenForSession(cred.user, forceRefresh);
    } catch (err) {
      showError(formatAuthError(err));
      setBusy(false);
    }
  });
}

if (googleBtn) {
  googleBtn.addEventListener("click", async () => {
    clearError();
    setBusy(true);
    showStatus("Waiting for Google sign-in confirmation...");
    try {
      const cred = await signInWithPopup(auth, googleProvider);
      await exchangeTokenForSession(cred.user);
    } catch (err) {
      showError(formatAuthError(err));
      setBusy(false);
    }
  });
}
