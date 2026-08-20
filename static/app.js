const codeEl = document.getElementById("code");
const paddingEl = document.getElementById("padding");
const paddingValueEl = document.getElementById("padding-value");
const statusEl = document.getElementById("status");
const imageEl = document.getElementById("image");
const errorEl = document.getElementById("error");
const pngButton = document.getElementById("download-png");
const svgButton = document.getElementById("download-svg");

let pngBlob = null;
let objectUrl = null;
let timer = null;
let seq = 0;

function schedule() {
  paddingValueEl.textContent = `${paddingEl.value}px`;
  clearTimeout(timer);
  timer = setTimeout(render, 250);
}

/** Returns a Blob, or throws an Error carrying the server's message. */
async function fetchRender(format) {
  const response = await fetch("/api/render", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      code: codeEl.value,
      padding: Number(paddingEl.value),
      format,
    }),
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.error || `Render failed (${response.status})`);
  }
  return response.blob();
}

async function render() {
  const id = ++seq;
  statusEl.textContent = "Rendering…";

  let blob;
  try {
    blob = await fetchRender("png");
  } catch (err) {
    if (id === seq) showError(errorMessage(err));
    return;
  }
  if (id !== seq) return; // a newer render already started

  if (objectUrl) URL.revokeObjectURL(objectUrl);
  pngBlob = blob;
  objectUrl = URL.createObjectURL(blob);
  imageEl.src = objectUrl;
  imageEl.hidden = false;
  errorEl.hidden = true;
  pngButton.disabled = false;
  svgButton.disabled = false;
  statusEl.textContent = `${Math.round(blob.size / 1024)} KB`;
}

function showError(message) {
  errorEl.textContent = message;
  errorEl.hidden = false;
  imageEl.hidden = true;
  pngButton.disabled = true;
  svgButton.disabled = true;
  statusEl.textContent = "";
}

function errorMessage(err) {
  return err instanceof TypeError
    ? "Backend unreachable — is the server running?"
    : err.message;
}

function save(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

pngButton.addEventListener("click", () => {
  // The preview blob is the PNG already — no need to ask the server again.
  if (pngBlob) save(pngBlob, "diagram.png");
});

svgButton.addEventListener("click", async () => {
  svgButton.disabled = true;
  try {
    save(await fetchRender("svg"), "diagram.svg");
    svgButton.disabled = false;
  } catch (err) {
    showError(errorMessage(err));
  }
});

codeEl.addEventListener("input", schedule);
paddingEl.addEventListener("input", schedule);
render();
