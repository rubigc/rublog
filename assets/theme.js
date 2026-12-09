const root = document.documentElement;
const toggleBtn = document.querySelector("#theme-toggle");
const toggleLabel = toggleBtn?.querySelector(".theme-toggle-label");
const portrait = document.querySelector(".profile-picture");

const STORAGE_KEY = "rublog-theme-mode";

function currentTheme() {
  return root.dataset.theme === "light" ? "light" : "dark";
}

function applyTheme(mode, persist = false) {
  const next = mode === "light" ? "light" : "dark";
  root.dataset.theme = next;
  if (toggleBtn && toggleLabel) {
    const targetLabel = next === "light" ? "Dark" : "Light";
    toggleLabel.textContent = targetLabel;
    toggleBtn.setAttribute("aria-label", `Switch to ${targetLabel.toLowerCase()} mode`);
    toggleBtn.setAttribute("aria-pressed", String(next === "light"));
  }
  if (persist) {
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {
      /* Preference still applies for this visit. */
    }
  }
}

if (toggleBtn) {
  applyTheme(currentTheme(), false);
  toggleBtn.hidden = false;
  toggleBtn.addEventListener("click", () => {
    applyTheme(currentTheme() === "light" ? "dark" : "light", true);
  });
}

if (root.dataset.defaultTheme === "system" && window.matchMedia) {
  const lightMedia = window.matchMedia("(prefers-color-scheme: light)");
  lightMedia.addEventListener("change", (event) => {
    let saved = null;
    try {
      saved = localStorage.getItem(STORAGE_KEY);
    } catch {
      /* Storage unavailable. */
    }
    if (!saved) applyTheme(event.matches ? "light" : "dark", false);
  });
}

// Fall back to monogram cleanly if an avatar image fails to load.
const permanent = portrait?.querySelector("img");
if (permanent) {
  permanent.decode().catch(() => {
    permanent.hidden = true;
  });
}

// Project pop-out modal dialogs.
document.addEventListener("click", (event) => {
  const trigger = event.target.closest("[data-project-dialog]");
  if (trigger) {
    const dialog = document.getElementById(trigger.dataset.projectDialog);
    if (dialog && typeof dialog.showModal === "function") dialog.showModal();
    return;
  }

  const closeBtn = event.target.closest("[data-close-dialog]");
  if (closeBtn) {
    closeBtn.closest("dialog")?.close();
    return;
  }

  if (event.target.matches("dialog.project-modal")) {
    event.target.close();
  }
});
