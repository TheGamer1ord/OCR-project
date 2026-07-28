const fileInput = document.getElementById("fileInput");
const dropZone = document.getElementById("dropZone");
const runBtn = document.getElementById("runBtn");
const saveBtn = document.getElementById("saveBtn");
const statusEl = document.getElementById("status");
const logEl = document.getElementById("log");
const originalImg = document.getElementById("original");
const resultImg = document.getElementById("result");

let sourceDataUrl = null;
let resultDataUrl = null;

function setStatus(msg) {
  statusEl.textContent = msg;
}

function log(line) {
  logEl.textContent += line + "\n";
  logEl.scrollTop = logEl.scrollHeight;
}

function clearLog() {
  logEl.textContent = "";
}

function readFile(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
}

async function onFile(file) {
  if (!file || !file.type.startsWith("image/")) {
    setStatus("Please choose an image file.");
    return;
  }
  sourceDataUrl = await readFile(file);
  resultDataUrl = null;
  originalImg.src = sourceDataUrl;
  resultImg.removeAttribute("src");
  runBtn.disabled = false;
  saveBtn.disabled = true;
  clearLog();
  setStatus(`Loaded: ${file.name}`);
}

fileInput.addEventListener("change", () => onFile(fileInput.files?.[0]));

dropZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropZone.classList.add("drag");
});
dropZone.addEventListener("dragleave", () => dropZone.classList.remove("drag"));
dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropZone.classList.remove("drag");
  onFile(e.dataTransfer.files?.[0]);
});

runBtn.addEventListener("click", async () => {
  if (!sourceDataUrl) return;
  runBtn.disabled = true;
  saveBtn.disabled = true;
  clearLog();
  setStatus("Starting… first run may take a minute while OCR loads.");

  const onProgress = (msg) => {
    if (msg?.type === "PROCESS_PROGRESS") {
      setStatus(msg.message || "Working…");
    }
  };
  chrome.runtime.onMessage.addListener(onProgress);

  try {
    const result = await chrome.runtime.sendMessage({
      type: "PROCESS_IMAGE_REQUEST",
      dataUrl: sourceDataUrl,
    });

    if (!result?.ok) {
      setStatus(result?.error || "Failed");
      log(result?.error || "Failed");
      return;
    }

    resultDataUrl = result.resultDataUrl;
    resultImg.src = resultDataUrl;
    saveBtn.disabled = false;

    log(`Found ${result.regions.length} text region(s):`);
    for (const r of result.regions) {
      log(`${r.text}  →  ${r.translation}`);
    }
    setStatus("Done — English overlay drawn on the image.");
  } catch (err) {
    setStatus(err?.message || String(err));
    log(err?.message || String(err));
  } finally {
    chrome.runtime.onMessage.removeListener(onProgress);
    runBtn.disabled = !sourceDataUrl;
  }
});

saveBtn.addEventListener("click", () => {
  if (!resultDataUrl) return;
  const a = document.createElement("a");
  a.href = resultDataUrl;
  a.download = "jp-en-ocr-overlay.png";
  a.click();
});
