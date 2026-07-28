import { detectJapaneseText } from "./lib/ocr.js";
import { translateMany } from "./lib/translate.js";
import { renderOverlay } from "./lib/overlay.js";

function loadImage(dataUrl) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error("Failed to decode image"));
    img.src = dataUrl;
  });
}

async function processImage(dataUrl, sendProgress) {
  sendProgress?.({ stage: "ocr", message: "Running Japanese OCR…" });

  const regions = await detectJapaneseText(dataUrl, (status, progress) => {
    sendProgress?.({
      stage: "ocr",
      message: `OCR: ${status}`,
      progress,
    });
  });

  if (!regions.length) {
    return {
      ok: false,
      error: "No Japanese text detected in this image.",
      regions: [],
    };
  }

  sendProgress?.({
    stage: "translate",
    message: `Translating ${regions.length} region(s) JA → EN…`,
  });

  const translations = await translateMany(
    regions.map((r) => r.text),
    (done, total) => {
      sendProgress?.({
        stage: "translate",
        message: `Translating ${done}/${total}…`,
        progress: done / total,
      });
    }
  );

  const annotated = regions.map((r, i) => ({
    ...r,
    translation: translations[i],
  }));

  sendProgress?.({ stage: "overlay", message: "Drawing overlay…" });
  const img = await loadImage(dataUrl);
  const resultDataUrl = renderOverlay(img, annotated);

  return {
    ok: true,
    resultDataUrl,
    regions: annotated,
  };
}

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message?.type !== "PROCESS_IMAGE") return;

  processImage(message.dataUrl, (progress) => {
    chrome.runtime.sendMessage({
      type: "PROCESS_PROGRESS",
      requestId: message.requestId,
      ...progress,
    });
  })
    .then((result) => sendResponse({ requestId: message.requestId, ...result }))
    .catch((err) =>
      sendResponse({
        requestId: message.requestId,
        ok: false,
        error: err?.message || String(err),
      })
    );

  return true;
});
