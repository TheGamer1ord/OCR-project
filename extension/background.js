const MENU_ID = "jp-en-ocr-overlay";
const OFFSCREEN_URL = "processor.html";

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({
      id: MENU_ID,
      title: "OCR Translate Japanese → English (overlay)",
      contexts: ["image"],
    });
  });
});

async function ensureOffscreen() {
  const contexts = await chrome.runtime.getContexts({
    contextTypes: ["OFFSCREEN_DOCUMENT"],
    documentUrls: [chrome.runtime.getURL(OFFSCREEN_URL)],
  });
  if (contexts.length) return;

  await chrome.offscreen.createDocument({
    url: OFFSCREEN_URL,
    reasons: ["WORKERS"],
    justification: "Run Japanese OCR and draw translation overlays on images.",
  });
}

function uuid() {
  return crypto.randomUUID();
}

async function processViaOffscreen(dataUrl, onProgress) {
  await ensureOffscreen();
  const requestId = uuid();

  const progressListener = (msg) => {
    if (msg?.type === "PROCESS_PROGRESS" && msg.requestId === requestId) {
      onProgress?.(msg);
    }
  };
  chrome.runtime.onMessage.addListener(progressListener);

  try {
    const result = await chrome.runtime.sendMessage({
      type: "PROCESS_IMAGE",
      requestId,
      dataUrl,
    });
    return result;
  } finally {
    chrome.runtime.onMessage.removeListener(progressListener);
  }
}

async function getImageDataUrlFromTab(tabId, srcUrl) {
  const [{ result }] = await chrome.scripting.executeScript({
    target: { tabId },
    func: async (url) => {
      const img =
        [...document.images].find((i) => i.currentSrc === url || i.src === url) ||
        null;
      if (!img) throw new Error("Image element not found on page");

      // Prefer fetching as blob to avoid canvas taint when possible
      try {
        const res = await fetch(url, { mode: "cors", credentials: "omit" });
        if (res.ok) {
          const blob = await res.blob();
          return await new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => resolve(reader.result);
            reader.onerror = reject;
            reader.readAsDataURL(blob);
          });
        }
      } catch {
        /* fall through */
      }

      const canvas = document.createElement("canvas");
      canvas.width = img.naturalWidth || img.width;
      canvas.height = img.naturalHeight || img.height;
      const ctx = canvas.getContext("2d");
      ctx.drawImage(img, 0, 0);
      return canvas.toDataURL("image/png");
    },
    args: [srcUrl],
  });
  return result;
}

chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  if (info.menuItemId !== MENU_ID || !tab?.id || !info.srcUrl) return;

  try {
    await chrome.tabs.sendMessage(tab.id, {
      type: "SHOW_STATUS",
      message: "Capturing image…",
    });

    let dataUrl;
    try {
      dataUrl = await getImageDataUrlFromTab(tab.id, info.srcUrl);
    } catch {
      // Direct fetch from extension (has host permission)
      const res = await fetch(info.srcUrl);
      const blob = await res.blob();
      dataUrl = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = reject;
        reader.readAsDataURL(blob);
      });
    }

    await chrome.tabs.sendMessage(tab.id, {
      type: "SHOW_STATUS",
      message: "OCR + translating (first run downloads models)…",
    });

    const result = await processViaOffscreen(dataUrl, async (p) => {
      await chrome.tabs.sendMessage(tab.id, {
        type: "SHOW_STATUS",
        message: p.message || "Working…",
      });
    });

    if (!result?.ok) {
      await chrome.tabs.sendMessage(tab.id, {
        type: "SHOW_STATUS",
        message: result?.error || "OCR failed",
        error: true,
      });
      return;
    }

    await chrome.tabs.sendMessage(tab.id, {
      type: "APPLY_OVERLAY",
      srcUrl: info.srcUrl,
      resultDataUrl: result.resultDataUrl,
      regions: result.regions,
    });
  } catch (err) {
    if (tab?.id) {
      await chrome.tabs.sendMessage(tab.id, {
        type: "SHOW_STATUS",
        message: err?.message || String(err),
        error: true,
      });
    }
  }
});

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message?.type === "PROCESS_IMAGE_REQUEST") {
    processViaOffscreen(message.dataUrl, (p) => {
      // Popup / other extension pages also receive PROCESS_PROGRESS
      chrome.runtime.sendMessage({
        type: "PROCESS_PROGRESS",
        message: p.message || "Working…",
        stage: p.stage,
        progress: p.progress,
      }).catch(() => {});

      if (sender.tab?.id) {
        chrome.tabs.sendMessage(sender.tab.id, {
          type: "SHOW_STATUS",
          message: p.message || "Working…",
        }).catch(() => {});
      }
    })
      .then(sendResponse)
      .catch((err) =>
        sendResponse({ ok: false, error: err?.message || String(err) })
      );
    return true;
  }
});
