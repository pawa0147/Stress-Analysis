document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector("form");
  const errorBox = document.getElementById("auth-error");
  const statusBox = document.getElementById("auth-status");
  const statusText = document.getElementById("auth-status-text");
  const submitBtn = document.getElementById("submit-btn");

  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    errorBox.classList.add("hidden");
    if (statusBox && statusText) {
      statusText.textContent = "Opening local session and loading your check-in...";
      statusBox.classList.remove("hidden");
    }
    submitBtn.disabled = true;

    const email = document.getElementById("email").value.trim();
    const nameInput = document.getElementById("name");
    const name = nameInput ? nameInput.value.trim() : "";

    try {
      const resp = await fetch("/auth/demo-login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, name }),
      });
      const data = await resp.json();
      if (!resp.ok || !data.ok) {
        throw new Error(data.error || "Sign-in failed.");
      }
      window.location.href = data.redirect;
    } catch (err) {
      if (statusBox) statusBox.classList.add("hidden");
      errorBox.textContent = err.message || "Could not start demo session.";
      errorBox.classList.remove("hidden");
      submitBtn.disabled = false;
    }
  });
});
