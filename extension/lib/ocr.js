/**
 * Japanese OCR via Tesseract.js (bundled for the extension).
 */

function extensionUrl(path) {
  if (typeof chrome !== "undefined" && chrome.runtime?.getURL) {
    return chrome.runtime.getURL(path);
  }
  return path;
}

let workerPromise = null;

export async function getOcrWorker(onProgress) {
  if (!workerPromise) {
    workerPromise = (async () => {
      if (typeof Tesseract === "undefined") {
        throw new Error("Tesseract.js failed to load");
      }
      const worker = await Tesseract.createWorker("jpn", 1, {
        workerPath: extensionUrl("vendor/worker.min.js"),
        corePath: extensionUrl("vendor/"),
        langPath: extensionUrl("tessdata"),
        gzip: true,
        workerBlobURL: false,
        logger: (m) => {
          if (onProgress && m.status) {
            onProgress(m.status, m.progress ?? 0);
          }
        },
      });
      // Better for manga/UI screenshots with mixed sizes
      await worker.setParameters({
        tessedit_pageseg_mode: "3", // fully automatic page segmentation
      });
      return worker;
    })();
  }
  return workerPromise;
}

/**
 * @returns {Promise<Array<{text:string, confidence:number, bbox:{x0:number,y0:number,x1:number,y1:number}}>>}
 */
export async function detectJapaneseText(imageSource, onProgress) {
  const worker = await getOcrWorker(onProgress);
  const result = await worker.recognize(imageSource);
  const words = result?.data?.words || [];

  const regions = words
    .filter((w) => (w.text || "").trim() && (w.confidence ?? 0) >= 40)
    .map((w) => ({
      text: w.text.trim(),
      confidence: w.confidence / 100,
      bbox: {
        x0: w.bbox.x0,
        y0: w.bbox.y0,
        x1: w.bbox.x1,
        y1: w.bbox.y1,
      },
    }));

  // Also merge line-level for cleaner overlays when words are fragmented
  const lines = (result?.data?.lines || [])
    .filter((l) => (l.text || "").trim() && (l.confidence ?? 0) >= 35)
    .map((l) => ({
      text: l.text.trim(),
      confidence: l.confidence / 100,
      bbox: {
        x0: l.bbox.x0,
        y0: l.bbox.y0,
        x1: l.bbox.x1,
        y1: l.bbox.y1,
      },
    }));

  // Prefer lines when available (better reading order / fewer boxes)
  return lines.length ? lines : regions;
}

export async function terminateOcr() {
  if (workerPromise) {
    try {
      const worker = await workerPromise;
      await worker.terminate();
    } catch {
      /* ignore */
    }
    workerPromise = null;
  }
}
