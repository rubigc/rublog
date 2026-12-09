const root = document.documentElement;
const menu = document.querySelector(".theme-menu");
const colors = document.querySelector("#theme-color");
const backdropSelect = document.querySelector("#theme-backdrop");
const fileInput = document.querySelector("#avatar-file");
const resetBtn = document.querySelector("#reset-theme");
const portrait = document.querySelector(".profile-picture");
const statusText = document.querySelector(".theme-status");

const STORAGE_KEY = "rublog-theme";
const defaultHue = root.dataset.defaultHue || "274";
const defaultBackdrop = root.dataset.defaultBackdrop || "grid";
let avatarHue = null;

// Sample the same centered square that the profile frame displays.
function sampleHue(image) {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 32;
  const ctx = canvas.getContext("2d");
  const size = Math.min(image.naturalWidth, image.naturalHeight);
  ctx.drawImage(
    image,
    (image.naturalWidth - size) / 2,
    (image.naturalHeight - size) / 2,
    size,
    size,
    0,
    0,
    32,
    32
  );
  const pixels = ctx.getImageData(0, 0, 32, 32).data;
  const weights = Array(24).fill(0);
  for (let i = 0; i < pixels.length; i += 4) {
    const [r, g, b, alpha] = pixels.subarray(i, i + 4);
    const high = Math.max(r, g, b);
    const range = high - Math.min(r, g, b);
    if (range < 18 || alpha < 32) continue;
    let sector;
    if (high === r) sector = (g - b) / range;
    else if (high === g) sector = 2 + (b - r) / range;
    else sector = 4 + (r - g) / range;
    weights[(Math.round(sector * 4) + 24) % 24] += range * alpha;
  }
  const peak = Math.max(...weights);
  return peak ? weights.indexOf(peak) * 15 : null;
}

function savePrefs() {
  try {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ color: colors.value, backdrop: backdropSelect.value })
    );
  } catch {
    /* Preferences still apply for the current visit. */
  }
}

function applyTheme() {
  const hue = colors.value === "avatar" ? avatarHue : colors.value;
  if (hue === null || hue === "") {
    root.style.setProperty("--theme-hue", defaultHue);
  } else {
    root.style.setProperty("--theme-hue", String(hue));
  }
  root.dataset.backdrop = backdropSelect.value || defaultBackdrop;
}

function readAvatar(image) {
  try {
    avatarHue = sampleHue(image);
  } catch {
    // Some browsers restrict canvas reads from local file:// or cross-origin images.
    avatarHue = null;
  }
  applyTheme();
}

// Initialize dropdowns from saved preferences or site.json defaults.
backdropSelect.value = defaultBackdrop;
if (Array.from(colors.options).some((opt) => opt.value === defaultHue)) {
  colors.value = defaultHue;
} else {
  colors.value = "avatar";
}

try {
  const savedRaw = localStorage.getItem(STORAGE_KEY);
  if (savedRaw) {
    const saved = JSON.parse(savedRaw);
    if (Array.from(colors.options).some((opt) => opt.value === saved.color)) {
      colors.value = saved.color;
    }
    if (Array.from(backdropSelect.options).some((opt) => opt.value === saved.backdrop)) {
      backdropSelect.value = saved.backdrop;
    }
  }
} catch {
  /* Ignore malformed or unavailable storage. */
}

colors.addEventListener("change", () => {
  applyTheme();
  savePrefs();
});

backdropSelect.addEventListener("change", () => {
  applyTheme();
  savePrefs();
});

resetBtn.addEventListener("click", () => {
  colors.value = Array.from(colors.options).some((opt) => opt.value === defaultHue)
    ? defaultHue
    : "avatar";
  backdropSelect.value = defaultBackdrop;
  statusText.textContent = "Reset to site defaults.";
  try {
    localStorage.removeItem(STORAGE_KEY);
  } catch {
    /* Storage unavailable. */
  }
  applyTheme();
});

const permanent = portrait.querySelector("img");
if (permanent) {
  permanent
    .decode()
    .then(() => {
      if (permanent.isConnected) readAvatar(permanent);
    })
    .catch(() => {
      permanent.hidden = true;
    });
}

document.querySelector("#try-avatar").addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", async () => {
  const file = fileInput.files[0];
  if (!file) return;
  const url = URL.createObjectURL(file);
  const photo = new Image();
  photo.alt = "";
  photo.src = url;
  try {
    await photo.decode();
    if (fileInput.files[0] !== file) return;
    portrait.querySelector("img")?.remove();
    portrait.append(photo);
    colors.value = "avatar";
    readAvatar(photo);
    savePrefs();
    statusText.textContent = "Avatar preview applied.";
  } catch {
    if (fileInput.files[0] === file) statusText.textContent = "Choose a readable image file.";
  } finally {
    URL.revokeObjectURL(url);
  }
});

menu.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    menu.open = false;
    menu.querySelector("summary").focus();
  }
});

document.addEventListener("click", (event) => {
  if (!menu.contains(event.target)) menu.open = false;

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

applyTheme();
menu.hidden = false;
